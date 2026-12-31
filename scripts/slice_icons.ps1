Add-Type -AssemblyName System.Drawing

$outIcons = "C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\mod_src\panorama\images"
New-Item -ItemType Directory -Path "$outIcons\heroes\selection" -Force | Out-Null
New-Item -ItemType Directory -Path "$outIcons\heroes\icons" -Force | Out-Null
New-Item -ItemType Directory -Path "$outIcons\spellicons" -Force | Out-Null

function Save-Crop($srcImg, $srcRect, $w, $h, $dstPath) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $dstRect = New-Object System.Drawing.Rectangle(0, 0, $w, $h)
    $g.DrawImage($srcImg, $dstRect, $srcRect, [System.Drawing.GraphicsUnit]::Pixel)
    $g.Dispose()
    $bmp.Save($dstPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    Write-Host "Saved $dstPath ($w x $h)"
}

# 1. REAL 3D STUDIO PHOTO of our Kaneki model -> selection card (256x384), top bar portrait (256x144), minimap/HP icon (32x32)
$portraitPath = "C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\mod_src\icons_raw\kaneki_3d_photo.png"
$pImg = [System.Drawing.Image]::FromFile($portraitPath)
$pw = $pImg.Width; $ph = $pImg.Height

# Vertical selection card (256x384)
Save-Crop $pImg (New-Object System.Drawing.Rectangle(0, 0, $pw, $ph)) 256 384 "$outIcons\heroes\selection\npc_dota_hero_bex.png"
# Landscape portrait bar (256x144) focused on face & glowing red eye
$barH = [int]($pw * 144 / 256)
$barY = [int]($ph * 0.14)
Save-Crop $pImg (New-Object System.Drawing.Rectangle(0, $barY, $pw, $barH)) 256 144 "$outIcons\heroes\npc_dota_hero_bex.png"
# Square minimap icon (32x32) focused on face
$sqSize = [int]($pw * 0.72)
$sqX = [int](($pw - $sqSize) / 2)
$sqY = [int]($ph * 0.12)
Save-Crop $pImg (New-Object System.Drawing.Rectangle($sqX, $sqY, $sqSize, $sqSize)) 32 32 "$outIcons\heroes\icons\npc_dota_hero_bex.png"
$pImg.Dispose()

# 2. Slice 3x2 Spell Icons Grid -> 128x128 Dota 2 spell icons
$gridPath = "C:\Users\dimaa\.gemini\antigravity\brain\1e68f45f-bc71-4f8a-a1ac-b2b6864efc0e\kaneki_spells_grid_1797415512883.jpg"
$gImg = [System.Drawing.Image]::FromFile($gridPath)
$cw = [int]($gImg.Width / 3)
$ch = [int]($gImg.Height / 2)
$pad = 12  # trim thin black grid borders

$map = @(
    @{ col=0; row=0; names=@("bex_madness") },
    @{ col=1; row=0; names=@("bex_cosmic_horrors") },
    @{ col=2; row=0; names=@("bex_eldritch_grasp") },
    @{ col=0; row=1; names=@("bex_shriek", "bex_shriek_stop") },
    @{ col=1; row=1; names=@("bex_howling_mass", "bex_engorge") },
    @{ col=2; row=1; names=@("bex_tendril", "bex_tendril_strike") }
)

foreach ($item in $map) {
    $rect = New-Object System.Drawing.Rectangle(($item.col * $cw + $pad), ($item.row * $ch + $pad), ($cw - 2 * $pad), ($ch - 2 * $pad))
    foreach ($n in $item.names) {
        Save-Crop $gImg $rect 128 128 "$outIcons\spellicons\$n.png"
    }
}
$gImg.Dispose()
Write-Host "All Kaneki portrait & spell icons sliced cleanly!"
