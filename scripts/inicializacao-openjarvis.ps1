[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateSet('Status', 'Habilitar', 'Desabilitar')]
    [string]$Acao = 'Status',
    [string]$Instalacao,
    [string]$Modelo = 'qwen2.5:3b',
    [ValidateRange(1, 65535)]
    [int]$Porta = 8765,
    [string]$PastaInicializacao = [Environment]::GetFolderPath('Startup')
)
$ErrorActionPreference = 'Stop'
$atalho = Join-Path $PastaInicializacao 'OpenJarvis Voz.lnk'
$iniciador = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\jarvis\openjarvis_autostart.py')).Path
if ($Acao -eq 'Status') {
    if (Test-Path -LiteralPath $atalho) { 'Atalho presente.' } else { 'Atalho ausente.' }
    return
}
if (-not $Instalacao) { throw 'Informe a pasta da instalação existente do OpenJarvis.' }
$raiz = (Resolve-Path -LiteralPath $Instalacao).Path
$python = Join-Path $raiz '.venv\Scripts\python.exe'
$pythonw = Join-Path $raiz '.venv\Scripts\pythonw.exe'
$cli = Join-Path $raiz '.venv\Scripts\jarvis.exe'
foreach ($arquivo in @($python, $pythonw, $cli)) {
    if (-not (Test-Path -LiteralPath $arquivo -PathType Leaf)) { throw 'Ambiente do OpenJarvis incompleto.' }
}
if ($Modelo -notmatch '^[A-Za-z0-9._-]+(?::[A-Za-z0-9._-]+)?$' -or $Modelo -match ':cloud$') {
    throw 'Modelo inválido para inicialização local.'
}
$shell = New-Object -ComObject WScript.Shell
if ($Acao -eq 'Desabilitar') {
    if (-not (Test-Path -LiteralPath $atalho -PathType Leaf)) { return }
    $existente = $shell.CreateShortcut($atalho)
    if ($existente.TargetPath -ne $pythonw -or -not $existente.Arguments.Contains($iniciador)) {
        throw 'Atalho não pertence a esta instalação; nenhuma alteração realizada.'
    }
    if ($PSCmdlet.ShouldProcess($atalho, 'Remover atalho do OpenJarvis')) { Remove-Item -LiteralPath $atalho }
    return
}
if (Test-Path -LiteralPath $atalho) { throw 'Atalho já existe; nenhuma alteração realizada.' }
& $python -c "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec('openjarvis.server.continuous_voice') else 1)"
if ($LASTEXITCODE -ne 0) { throw 'Extensão de voz contínua não está instalada neste ambiente.' }
if ($PSCmdlet.ShouldProcess($atalho, 'Criar atalho de inicialização do OpenJarvis')) {
    $novo = $shell.CreateShortcut($atalho)
    $novo.TargetPath = $pythonw
    $novo.Arguments = ('"{0}" --home "{1}" --model "{2}" --port {3}' -f $iniciador, $raiz, $Modelo, $Porta)
    $novo.WorkingDirectory = $raiz
    $novo.Description = 'Inicia o OpenJarvis local com voz contínua.'
    $novo.Save()
}
