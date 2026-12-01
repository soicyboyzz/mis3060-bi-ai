<#
HW7 Part D, Power BI side - export the reconciled values from the OPEN hw07.pbix.

Runs the DAX queries in dashboard/export_queries.dax against the model that Power BI
Desktop has open (the engine behind DAX query view) and writes reports/powerbi_values.csv
in the HW6 long format: measure, slice, value. Values are unrounded ("R" format).

Run in Windows PowerShell with hw07.pbix open in Power BI Desktop:
    powershell -ExecutionPolicy Bypass -File hw07/scripts/04_export_powerbi_values.ps1

-DryRun sends the measures in dashboard/model/measures.json as query-scoped measures
(DEFINE MEASURE), so the queries can be tested before the measures are saved in the model.
The submitted powerbi_values.csv is always exported WITHOUT -DryRun, from the saved file.
-OutFile writes somewhere other than reports/powerbi_values.csv.
#>
param([switch]$DryRun, [string]$OutFile)
$ErrorActionPreference = "Stop"
$hw = Split-Path -Parent $PSScriptRoot
$bin = "C:\Program Files\Microsoft Power BI Desktop\bin"
Add-Type -Path "$bin\Microsoft.PowerBI.AdomdClient.dll"

$portFile = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" -Recurse -Filter msmdsrv.port.txt |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $portFile) { throw "Power BI Desktop is not running with a model open." }
$port = [Text.Encoding]::Unicode.GetString([IO.File]::ReadAllBytes($portFile.FullName)).Trim([char]0, ' ')

$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
$conn.Open()
$inv = [Globalization.CultureInfo]::InvariantCulture
$prefix = ""
if ($DryRun) {
    $spec = Get-Content (Join-Path $hw "dashboard\model\measures.json") -Raw -Encoding UTF8 | ConvertFrom-Json
    $defs = @(foreach ($t in $spec.tables) { "TABLE '$($t.name)' = $($t.expression)" })
    $defs += foreach ($c in $spec.columns) { "COLUMN '$($c.table)'[$($c.name)] = $($c.expression)" }
    $defs += foreach ($m in $spec.measures) { "MEASURE '_Measures'[$($m.name)] = $($m.expression)" }
    $prefix = "DEFINE`n" + ($defs -join "`n") + "`n"
}

function Run([string]$dax, [switch]$Raw) {
    $cmd = $conn.CreateCommand(); $cmd.CommandText = if ($Raw) { $dax } else { $prefix + $dax }
    $r = $cmd.ExecuteReader(); $rows = @()
    while ($r.Read()) {
        $o = [ordered]@{}
        for ($i = 0; $i -lt $r.FieldCount; $i++) { $o[$r.GetName($i)] = $r.GetValue($i) }
        $rows += [pscustomobject]$o
    }
    $r.Close(); return $rows
}
function Strip([string]$n) { if ($n -match '^\[(.*)\]$') { return $Matches[1] } return $n }
function Fmt($v) {
    if ($v -is [DBNull] -or $null -eq $v) { return "" }
    if ($v -is [double]) { return $v.ToString("R", $inv) }
    if ($v -is [decimal] -or $v -is [long] -or $v -is [int]) { return $v.ToString($inv) }
    return [string]$v
}

# Make sure the connected model is the HW7 file (it has [Market Change]), not another open report.
if (-not $DryRun) {
    $check = Run -Raw 'EVALUATE ROW ( "n", COUNTROWS ( FILTER ( INFO.VIEW.MEASURES (), [Table] = "_Measures" && [Name] = "Market Change" ) ) )'
    if ($check[0].'[n]' -ne 1) { throw "Connected model has no [Market Change] measure: is hw07.pbix the last Power BI file opened?" }
}

$text = Get-Content (Join-Path $hw "dashboard\export_queries.dax") -Raw -Encoding UTF8
$blocks = [regex]::Split($text, "(?m)^-- slice: ") | Select-Object -Skip 1
$out = New-Object System.Collections.Generic.List[object]
foreach ($b in $blocks) {
    $nl = $b.IndexOf("`n")
    $spec = $b.Substring(0, $nl).Trim(); $dax = $b.Substring($nl + 1)
    foreach ($row in (Run $dax)) {
        $names = $row.PSObject.Properties.Name
        if ($spec -like "col=*") {
            $parts = @{}; $spec.Split(";") | ForEach-Object { $k, $v = $_.Split("=", 2); $parts[$k] = $v }
            $key = $names | Where-Object { $_ -like "*[[]$($parts.col)]" } | Select-Object -First 1
            $label = $parts.label.Replace("{}", (Fmt $row.$key))
        } else { $key = $null; $label = $spec }
        foreach ($n in $names) {
            if ($n -eq $key) { continue }
            $out.Add([pscustomobject]@{ measure = (Strip $n); slice = $label; value = Fmt $row.$n })
        }
    }
}
$csv = if ($OutFile) { $OutFile } else { Join-Path $hw "reports\powerbi_values.csv" }
New-Item -ItemType Directory -Force (Split-Path -Parent $csv) | Out-Null
$out | Export-Csv $csv -NoTypeInformation -Encoding UTF8
"wrote $($out.Count) values -> $csv"
$conn.Close()
