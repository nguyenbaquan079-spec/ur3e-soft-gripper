$ErrorActionPreference = 'Stop'
$repoRoot = (Split-Path -Parent $PSScriptRoot).Replace('\', '/')
$expectedRemote = 'https://github.com/nguyenbaquan079-spec/ur3e-soft-gripper.git'
$git = Join-Path $env:ProgramFiles 'Git\cmd\git.exe'
$gh = Join-Path $env:ProgramFiles 'GitHub CLI\gh.exe'
$env:PATH = "$(Split-Path -Parent $gh);$env:PATH"
$env:GIT_TERMINAL_PROMPT = '0'

Set-Location -LiteralPath $repoRoot
$gitOptions = @(
    '-c', "safe.directory=$repoRoot",
    '-c', 'http.sslBackend=openssl',
    '-c', 'credential.helper=',
    '-c', 'credential.helper=!gh auth git-credential'
)

function Invoke-ProjectGit {
    & $git @gitOptions @args
    if ($LASTEXITCODE -ne 0) {
        throw "Git exited with code $LASTEXITCODE while running $($args[0])."
    }
}

$gitDir = Invoke-ProjectGit rev-parse --absolute-git-dir
$logPath = Join-Path $gitDir 'ur3e-sync.log'

function Write-SyncResult($Message) {
    Set-Content -LiteralPath $logPath -Value ("{0} {1}" -f (Get-Date -Format o), $Message) -Encoding UTF8
    Write-Output $Message
}

try {
    $branch = Invoke-ProjectGit symbolic-ref --quiet --short HEAD
    if ($branch -ne 'main') {
        Write-SyncResult "Skipped while the active branch is $branch."
        exit 0
    }
    $pushUrl = Invoke-ProjectGit remote get-url --push --all origin
    if (@($pushUrl).Count -ne 1 -or $pushUrl -ne $expectedRemote) {
        throw 'The origin push URL does not match the project repository.'
    }
    $fetchUrl = Invoke-ProjectGit remote get-url origin
    if ($fetchUrl -ne $expectedRemote) {
        throw 'The origin fetch URL does not match the project repository.'
    }
    foreach ($marker in @('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply', 'sequencer')) {
        if (Test-Path -LiteralPath (Join-Path $gitDir $marker)) {
            Write-SyncResult 'Skipped while a Git operation is in progress.'
            exit 0
        }
    }

    $staged = Invoke-ProjectGit diff --cached --name-only
    if ($staged) {
        Write-SyncResult 'Skipped because there are already staged changes.'
        exit 0
    }

    Invoke-ProjectGit add --ignore-removal -- .
    $staged = Invoke-ProjectGit diff --cached --name-only
    if ($staged) {
        $stamp = Get-Date -Format 'yyyy-MM-dd HH:mm'
        Invoke-ProjectGit commit -m "Update UR3e project ($stamp)"
    }

    $localCommit = Invoke-ProjectGit rev-parse HEAD
    $remoteRef = Invoke-ProjectGit ls-remote --exit-code origin refs/heads/main
    if (($remoteRef -split '\s+')[0] -eq $localCommit) {
        Write-SyncResult "Already synced at $localCommit."
        exit 0
    }

    Invoke-ProjectGit push origin HEAD:refs/heads/main
    $remoteRef = Invoke-ProjectGit ls-remote --exit-code origin refs/heads/main
    if (($remoteRef -split '\s+')[0] -ne $localCommit) {
        throw 'The branch tip could not be verified after the push.'
    }
    Write-SyncResult "Synced main at $localCommit."
}
catch {
    Write-SyncResult "Sync failed. $($_.Exception.Message)"
    exit 1
}
