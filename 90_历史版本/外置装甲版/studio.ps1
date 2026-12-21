param([int]$Width=1920,[int]$Grid=2,[int]$AO=3,[string]$Views="19,5,17,15,0",[string]$Prefix="hero")
$ErrorActionPreference="Stop"
Add-Type -AssemblyName System.Drawing
Add-Type -LiteralPath (Join-Path $PSScriptRoot 'Studio.cs') -CompilerOptions '/optimize'
foreach($num in $Views.Split(',')){
 $clock=[Diagnostics.Stopwatch]::StartNew()
 $id=[int]$num
 $name=if($id -eq 0){"_detail"}else{"$id"}
 $data=[AresStudio]::Render((Join-Path $PSScriptRoot 'scene.bin'),$id,$Width,$Grid,$AO)
 $height=[int]($Width*9/16)
 $b=[Drawing.Bitmap]::new($Width,$height)
 $bd=$b.LockBits([Drawing.Rectangle]::new(0,0,$Width,$height),[Drawing.Imaging.ImageLockMode]::WriteOnly,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
 [Runtime.InteropServices.Marshal]::Copy($data,0,$bd.Scan0,$data.Length)
 $b.UnlockBits($bd)
 $b.Save((Join-Path $PSScriptRoot "$Prefix$name.png"),[Drawing.Imaging.ImageFormat]::Png)
 $b.Dispose()
 Write-Output "$name $($clock.Elapsed.TotalSeconds)"
}
