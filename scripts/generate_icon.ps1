$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$assetDir = Join-Path $PSScriptRoot '..\assets'
New-Item -ItemType Directory -Path $assetDir -Force | Out-Null

function New-IconBitmap([int]$size) {
    $bitmap = [System.Drawing.Bitmap]::new($size, $size, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $graphics.ScaleTransform($size / 192.0, $size / 192.0)

    $path = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $path.AddArc(17, 17, 84, 84, 180, 90)
    $path.AddArc(91, 17, 84, 84, 270, 90)
    $path.AddArc(91, 91, 84, 84, 0, 90)
    $path.AddArc(17, 91, 84, 84, 90, 90)
    $path.CloseFigure()
    $gradient = [System.Drawing.Drawing2D.LinearGradientBrush]::new(
        [System.Drawing.Point]::new(25, 25), [System.Drawing.Point]::new(167, 167),
        [System.Drawing.Color]::FromArgb(255, 255, 73, 105),
        [System.Drawing.Color]::FromArgb(255, 225, 29, 72))
    $graphics.FillPath($gradient, $path)

    $white = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::White)
    $play = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $play.AddPolygon([System.Drawing.Point[]]@(
        [System.Drawing.Point]::new(63, 58), [System.Drawing.Point]::new(63, 103),
        [System.Drawing.Point]::new(111, 78)))
    $graphics.FillPath($white, $play)

    $pen = [System.Drawing.Pen]::new([System.Drawing.Color]::White, 8)
    $pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $graphics.DrawLine($pen, 96, 111, 96, 138)
    $graphics.DrawLine($pen, 96, 138, 110, 124)
    $graphics.DrawLine($pen, 96, 138, 82, 124)
    $graphics.DrawLine($pen, 76, 151, 116, 151)

    $graphics.Dispose(); $path.Dispose(); $gradient.Dispose()
    $white.Dispose(); $play.Dispose(); $pen.Dispose()
    return $bitmap
}

$pngPath = Join-Path $assetDir 'youvideo-icon.png'
$png = New-IconBitmap 512
$png.Save($pngPath, [System.Drawing.Imaging.ImageFormat]::Png)
$png.Dispose()

# Windows accepts PNG-compressed images in ICO entries; this keeps all sizes crisp.
$sizes = @(16, 24, 32, 48, 64, 128, 256)
$entries = foreach ($size in $sizes) {
    $bitmap = New-IconBitmap $size
    $stream = [System.IO.MemoryStream]::new()
    $bitmap.Save($stream, [System.Drawing.Imaging.ImageFormat]::Png)
    $bitmap.Dispose()
    [pscustomobject]@{ Size = $size; Bytes = $stream.ToArray() }
    $stream.Dispose()
}

$icoPath = Join-Path $assetDir 'youvideo-icon.ico'
$file = [System.IO.File]::Create($icoPath)
$writer = [System.IO.BinaryWriter]::new($file)
$writer.Write([uint16]0); $writer.Write([uint16]1); $writer.Write([uint16]$entries.Count)
$offset = 6 + 16 * $entries.Count
foreach ($entry in $entries) {
    $dimension = if ($entry.Size -eq 256) { 0 } else { [byte]$entry.Size }
    $writer.Write([byte]$dimension); $writer.Write([byte]$dimension)
    $writer.Write([byte]0); $writer.Write([byte]0)
    $writer.Write([uint16]1); $writer.Write([uint16]32)
    $writer.Write([uint32]$entry.Bytes.Length); $writer.Write([uint32]$offset)
    $offset += $entry.Bytes.Length
}
foreach ($entry in $entries) { $writer.Write($entry.Bytes) }
$writer.Dispose(); $file.Dispose()

Write-Output "Created $pngPath and $icoPath"
