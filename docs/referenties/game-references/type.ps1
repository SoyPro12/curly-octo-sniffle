Add-Type -AssemblyName System.Drawing
$b=New-Object Drawing.Bitmap 1080,1920
$g=[Drawing.Graphics]::FromImage($b)
$g.Clear([Drawing.Color]::FromArgb(9,10,14))
$g.TextRenderingHint='AntiAliasGridFit'
function Write-Caption($s,$f,$z,$y,$color){
 $font=New-Object Drawing.Font $f,$z,([Drawing.FontStyle]::Bold),([Drawing.GraphicsUnit]::Pixel)
 $brush=New-Object Drawing.SolidBrush ([Drawing.ColorTranslator]::FromHtml($color))
 $g.DrawString($s,$font,$brush,[float]((1080-$g.MeasureString($s,$font).Width)/2),[float]$y)
}
Write-Caption 'R O B O T   R O G U E L I T E' 'Consolas' 27 534 '#E16B63'
Write-Caption 'UNIT 20   vs   GOLIATH' 'Bahnschrift' 74 588 '#F6F4ED'
Write-Caption 'P U L S E    C O U N T E R' 'Consolas' 29 1255 '#D9DFE5'
$b.Save("$PWD\titling.png",[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$b.Dispose()
