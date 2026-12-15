# Installe (la première fois) et lance le jeu sous Windows. Appelé par Jouer.bat ; -Installer : installe sans lancer.
param([switch]$Installer)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try {
    $loader = Join-Path $PSScriptRoot 'client\loader.swf'
    if (-not (Test-Path -LiteralPath $loader)) { throw "Dossier incomplet : fais un clic droit sur le fichier zip, puis Extraire tout." }
    $app = Join-Path $PSScriptRoot 'lecteur\flashplayer.exe'
    if (-not (Test-Path -LiteralPath $app)) {
        Write-Host 'Téléchargement du lecteur (16 Mo)...'
        New-Item -ItemType Directory -Force (Split-Path $app) | Out-Null
        $tmp = "$app.tmp.exe"
        [Net.ServicePointManager]::SecurityProtocol = 'Tls12'
        Invoke-WebRequest -UseBasicParsing 'https://fpdownload.macromedia.com/pub/flashplayer/updaters/32/flashplayer_32_sa.exe' -OutFile $tmp
        $sign = Get-AuthenticodeSignature -LiteralPath $tmp
        if ($sign.Status -ne 'Valid' -or $sign.SignerCertificate.Subject -notmatch 'O="?Adobe') {
            Remove-Item -LiteralPath $tmp
            throw "Lecteur refusé : signature d'Adobe absente ($($sign.Status))."
        }
        Move-Item -LiteralPath $tmp $app
    }
    # Autorise ce dossier, et lui seul, à se connecter au serveur (avec BOM : sinon un nom d'utilisateur accentué est mal lu)
    $conf = Join-Path $env:APPDATA 'Macromedia\Flash Player'
    $trust = Join-Path $conf '#Security\FlashPlayerTrust'
    New-Item -ItemType Directory -Force $trust | Out-Null
    [IO.File]::WriteAllText((Join-Path $trust 'dofus-amis.cfg'), (Join-Path $PSScriptRoot 'client\') + "`r`n", (New-Object Text.UTF8Encoding $true))
    if ($Installer) { Write-Host 'Prêt. Pour jouer : double-clic sur Jouer.bat'; exit 0 }
    # Copie des textes du jeu, refaite au lancement : périmée, elle affiche « undefined »
    $cache = Join-Path $conf '#SharedObjects'
    if ((Test-Path -LiteralPath $cache) -and -not (Get-Process flashplayer -ErrorAction SilentlyContinue)) {
        Get-ChildItem -LiteralPath $cache -Recurse -File |
            Where-Object { $_.FullName -match '\\localhost\\' -and $_.Name -match '^(ANKLANGSO|ANKXTRASO.*)\.sol$' } | Remove-Item -Force
    }
    # Pas Start-Process : il ajoute un espace après le chemin, et le lecteur n'ouvre alors pas le jeu
    # jeu.swf ouvre loader.swf sans le menu du clic droit
    $game = Join-Path $PSScriptRoot 'client\jeu.swf'
    if (-not (Test-Path -LiteralPath $game)) { $game = $loader }
    & $app $game
} catch { Write-Host "ERREUR : $_" -ForegroundColor Red; exit 1 }
