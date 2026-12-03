param([string]$Source = (Join-Path (Split-Path $PSScriptRoot -Parent) '..\weknora'))
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$toolRoot = Join-Path $projectRoot '.local\weknora-tools'
$runtimeRoot = Join-Path $projectRoot '.local\weknora-runtime'
$goExe = Join-Path $toolRoot 'go\bin\go.exe'
$gccExe = Join-Path $toolRoot 'mingw64\bin\gcc.exe'
if (!(Test-Path -LiteralPath $goExe) -or !(Test-Path -LiteralPath $gccExe)) {
    throw 'Install the verified portable Go/MinGW toolchains described in docs/weknora-integration.md first.'
}
$env:GOPATH = Join-Path $toolRoot 'gopath'
$env:GOMODCACHE = Join-Path $toolRoot 'gomodcache'
$env:GOCACHE = Join-Path $toolRoot 'gocache'
$env:GOTOOLCHAIN = 'local'
$env:GOPROXY = 'https://goproxy.cn,direct'
$env:CGO_ENABLED = '1'
$env:CC = $gccExe
$env:CXX = Join-Path $toolRoot 'mingw64\bin\g++.exe'
$env:PATH = (Join-Path $toolRoot 'mingw64\bin') + ';' + $env:PATH
$env:GOLANG_PROTOBUF_REGISTRATION_CONFLICT = 'warn'
$includeRoot = Join-Path $toolRoot 'include'
New-Item -ItemType Directory -Force $runtimeRoot, $includeRoot | Out-Null
$sqlitePackage = Join-Path $env:GOMODCACHE 'github.com\mattn\go-sqlite3@v1.14.24'
if (!(Test-Path -LiteralPath (Join-Path $sqlitePackage 'sqlite3-binding.h'))) {
    Push-Location $Source
    try { & $goExe mod download github.com/mattn/go-sqlite3; if ($LASTEXITCODE -ne 0) { throw 'SQLite dependency download failed' } }
    finally { Pop-Location }
}
# Match the header to the SQLite implementation already pinned by upstream.
Copy-Item -LiteralPath (Join-Path $sqlitePackage 'sqlite3-binding.h') -Destination (Join-Path $includeRoot 'sqlite3.h')
Copy-Item -LiteralPath (Join-Path $sqlitePackage 'sqlite3ext.h') -Destination (Join-Path $includeRoot 'sqlite3ext.h')
$env:CGO_CFLAGS = '-Wno-deprecated-declarations -I' + ($includeRoot -replace '\\','/')
Push-Location $Source
try {
    & $goExe build -p 2 -buildvcs=false -tags sqlite_fts5 -ldflags '-w -s -X github.com/Tencent/WeKnora/internal/handler.Edition=lite -X github.com/Tencent/WeKnora/internal/handler.Version=v0.9.1 -X github.com/Tencent/WeKnora/internal/handler.CommitID=71c32af9273482e0dad013d0e3bea2f4d719516c -X google.golang.org/protobuf/reflect/protoregistry.conflictPolicy=warn' -o (Join-Path $runtimeRoot 'WeKnora-lite.exe') ./cmd/server
    if ($LASTEXITCODE -ne 0) { throw 'WeKnora backend build failed' }
}
finally { Pop-Location }
