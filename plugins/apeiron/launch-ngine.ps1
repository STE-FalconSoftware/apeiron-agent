# Generated with the engine; an edit here is lost at the next plugin update.
# The plugin's MCP server command (.mcp.json, key `ngine`). It runs `ngine` with these arguments
# and stdio passed through, found on PATH, else in the default install folder
# %LOCALAPPDATA%\Programs\Ngine\bin
# so a fresh install works before the client restarts. With no `ngine` it serves the "engine
# unavailable" MCP answers `ngine` itself gives when it cannot start (initialize carries the
# reason as instructions, one tool `engine_unavailable`), so the agent reads what to install instead
# of a closed connection. It never downloads or installs anything.
# The engine-unavailable server for launch-ngine.cmd (one JSON-RPC message per line).
$msg = '"Apeiron Engine is not available to this session: the `ngine` command is not on PATH and not in the default install folder (%LOCALAPPDATA%\\Programs\\Ngine\\bin)\nWhat to do: run `ngine doctor` (or `ngine where`) in a terminal to see what was searched. If no engine is installed, sign in at https://www.apeironengine.com and run the installer; then reconnect this MCP server (in Claude Code: /mcp, then reconnect ngine) or restart the client."'
$ErrorActionPreference = 'Stop'
try {
    $utf8 = New-Object System.Text.UTF8Encoding $false
    [Console]::InputEncoding = $utf8
    [Console]::OutputEncoding = $utf8
} catch {}
function J($v) { if ($null -eq $v) { 'null' } else { ConvertTo-Json -InputObject $v -Compress } }
function Say([string]$line) { [Console]::Out.WriteLine($line); [Console]::Out.Flush() }
[Console]::Error.WriteLine('launch-ngine: no ngine on PATH or in the default install folder; serving engine_unavailable')
while ($null -ne ($line = [Console]::In.ReadLine())) {
    $t = $line.Trim()
    if ($t.Length -eq 0) { continue }
    try { $req = ConvertFrom-Json -InputObject $t } catch {
        Say ('{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":' + (J ('parse error: ' + $_.Exception.Message)) + '}}')
        continue
    }
    if ($req -isnot [System.Management.Automation.PSCustomObject]) { continue }
    $idp = $req.PSObject.Properties['id']
    if ($null -eq $idp) { continue }
    $id = J $idp.Value
    $m = $req.method
    if ($m -isnot [string]) { $m = '' }
    # `continue` inside a PowerShell `switch` leaves the switch, not the loop: hence the if chain.
    $r = $null
    if ($m -ceq 'initialize') {
        $pv = $null
        if ($req.params -is [System.Management.Automation.PSCustomObject]) { $pv = $req.params.protocolVersion }
        if ($pv -isnot [string]) { $pv = '2025-06-18' }
        $r = '{"protocolVersion":' + (J $pv) + ',"capabilities":{"tools":{}},"serverInfo":{"name":"ngine-unavailable","version":"0.2.0-preview.11"},"instructions":' + $msg + '}'
    } elseif ($m -ceq 'ping') {
        $r = '{}'
    } elseif ($m -ceq 'tools/list') {
        $r = '{"tools":[{"name":"engine_unavailable","description":' + $msg + ',"inputSchema":{"type":"object","properties":{}}}]}'
    } elseif ($m -ceq 'tools/call') {
        $r = '{"content":[{"type":"text","text":' + $msg + '}],"isError":true}'
    }
    if ($null -eq $r) {
        Say ('{"jsonrpc":"2.0","id":' + $id + ',"error":{"code":-32603,"message":' + $msg + '}}')
    } else {
        Say ('{"jsonrpc":"2.0","id":' + $id + ',"result":' + $r + '}')
    }
}
