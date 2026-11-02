param(
    [string]$Repo = 'E:\Code\Unity Hub\Code\CoupleJudge',
    [string]$BackendImage = 'couplejudge-backend:local'
)
$ErrorActionPreference = 'Stop'

function Invoke-Docker {
    param([string[]]$DockerArgs)
    & docker @DockerArgs
    if ($LASTEXITCODE -ne 0) { throw "Docker command failed with exit code $LASTEXITCODE" }
}

$revisionFile = Join-Path $Repo 'backend\tests\test_http_concurrency_revision.py'
$atomicFile = Join-Path $Repo 'backend\tests\test_http_concurrency_atomic.py'
foreach ($file in @($revisionFile, $atomicFile)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing test: $file" }
}
$backendId = (Invoke-Docker -DockerArgs @('image', 'inspect', '--format', '{{.Id}}', $BackendImage)).Trim()
$mysqlId = (Invoke-Docker -DockerArgs @('image', 'inspect', '--format', '{{.Id}}', 'mysql:8.0')).Trim()
$containerName = 'btwn-mysql-probe-' + [guid]::NewGuid().ToString('N').Substring(0,12)
Write-Output "Backend image: $backendId"
Write-Output "MySQL image: $mysqlId"
Write-Output "Isolated temporary container: $containerName"
Write-Output 'No ports, no project writes, no Alembic. Test data uses tmpfs.'

$created = $false
try {
    Invoke-Docker -DockerArgs @('run', '-d', '--name', $containerName, '--network', 'none', '--tmpfs', '/var/lib/mysql', '--env', 'MYSQL_ALLOW_EMPTY_PASSWORD=yes', $mysqlId)
    $created = $true
    $ready = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        & docker exec $containerName sh -c 'mysqladmin --protocol=tcp -h127.0.0.1 -uroot ping --silent >/dev/null 2>&1' | Out-Null
        if ($LASTEXITCODE -eq 0) { $ready = $true; break }
        Start-Sleep -Seconds 2
    }
    if (-not $ready) { throw 'MySQL did not become ready within 120 seconds.' }
    Invoke-Docker -DockerArgs @('exec', $containerName, 'mysql', '--protocol=socket', '-uroot', '-e', 'SELECT VERSION(); CREATE DATABASE btwn_probe_revision CHARACTER SET utf8mb4; CREATE DATABASE btwn_probe_outcome CHARACTER SET utf8mb4; CREATE DATABASE btwn_probe_recommendation CHARACTER SET utf8mb4;')

    $adapter = @'
import sys, unittest
from pathlib import Path
from sqlalchemy import inspect

source = Path('/tmp/probe.py').read_text(encoding='utf-8-sig')
assert source.count('        self.tmp =') == 1, 'Unexpected setup layout'
assert source.count('        self.tmp.cleanup()') == 1, 'Unexpected cleanup layout'
start = source.index('        self.tmp =')
end = source.index('        Base.metadata.create_all(self.engine)', start)
replacement = '''        databases = {
            'test_simultaneous_v1_revisions_only_one_wins': 'btwn_probe_revision',
            'test_simultaneous_outcomes_only_one_wins': 'btwn_probe_outcome',
            'test_simultaneous_recommendations_only_one_wins': 'btwn_probe_recommendation',
        }
        database = databases[self._testMethodName]
        self.engine = create_engine('mysql+pymysql://root@127.0.0.1/' + database + '?charset=utf8mb4', pool_pre_ping=True)
        assert not inspect(self.engine).get_table_names(), 'Expected an empty dedicated database'
        assert len(Base.metadata.tables) == 11, 'Expected 11 models'
        print('MySQL test database:', database)
'''
source = source[:start] + replacement + source[end:]
source = source.replace('        self.tmp.cleanup()', '        pass')
scope = {'__name__': 'btwn_isolated_probe', 'inspect': inspect}
exec(compile(source, '/tmp/probe.py', 'exec'), scope)
classes = [value for value in scope.values() if isinstance(value, type) and issubclass(value, unittest.TestCase)]
assert len(classes) == 1, 'Expected exactly one test class'
suite = unittest.defaultTestLoader.loadTestsFromTestCase(classes[0])
assert suite.countTestCases() == int(sys.argv[1]), 'Unexpected test count'
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
'@
    foreach ($probe in @(@($revisionFile, '1'), @($atomicFile, '2'))) {
        $mount = 'type=bind,source=' + $probe[0] + ',target=/tmp/probe.py,readonly'
        Invoke-Docker -DockerArgs @('run', '--rm', '--network', "container:$containerName", '--read-only', '--mount', $mount, '--entrypoint', 'python', $backendId, '-c', $adapter, $probe[1])
    }
    Write-Output 'PASS: all 3 MySQL HTTP concurrency tests passed.'
} finally {
    if ($created) {
        Write-Output "Removing only this run's temporary container: $containerName"
        & docker rm -f -v $containerName
        if ($LASTEXITCODE -ne 0) { Write-Warning "Cleanup failed; inspect container $containerName" }
    }
}
