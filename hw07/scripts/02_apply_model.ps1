<#
HW7 - add the HW7 model objects to the model that Power BI Desktop has open.

Reads hw07/dashboard/model/measures.json and, through the Tabular Object Model that
ships with Power BI Desktop (the same API external tools use), creates or updates:
  * every measure in _Measures (expression, format string, display folder, description)
  * the calculated table 'Bridge Step' (Step sorted by Order) for the waterfall
  * the calculated column dim_client[Client] (name + id, unique per client)
Then it recalculates the new table and column. Save the file in Power BI afterwards.

Run in Windows PowerShell with the HW7 report open in Power BI Desktop:
    powershell -ExecutionPolicy Bypass -File hw07/scripts/02_apply_model.ps1
#>
$ErrorActionPreference = "Stop"
$hw = Split-Path -Parent $PSScriptRoot
$bin = "C:\Program Files\Microsoft Power BI Desktop\bin"
Add-Type -Path "$bin\Microsoft.PowerBI.Tabular.dll"

$portFile = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" -Recurse -Filter msmdsrv.port.txt |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $portFile) { throw "Power BI Desktop is not running with a model open." }
$port = [Text.Encoding]::Unicode.GetString([IO.File]::ReadAllBytes($portFile.FullName)).Trim([char]0, ' ')

$spec = Get-Content (Join-Path $hw "dashboard\model\measures.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$server = New-Object Microsoft.AnalysisServices.Tabular.Server
$server.Connect("Data Source=localhost:$port")
try {
    $model = $server.Databases[0].Model
    foreach ($t in "_Measures", "dim_client", "dim_date", "fact_portfolio_snapshot", "fact_transactions") {
        if (-not $model.Tables.Contains($t)) { throw "Connected model has no table '$t': is the HW7 report the last Power BI file opened?" }
    }
    $mt = $model.Tables["_Measures"]

    # ---- measures
    $added = 0; $updated = 0
    foreach ($m in $spec.measures) {
        $meas = $mt.Measures.Find($m.name)
        if ($null -eq $meas) { $meas = New-Object Microsoft.AnalysisServices.Tabular.Measure; $meas.Name = $m.name; $mt.Measures.Add($meas); $added++ } else { $updated++ }
        $meas.Expression = $m.expression
        $meas.DisplayFolder = $m.folder
        $meas.Description = $m.source
        $meas.FormatString = if ($m.format) { $m.format } else { "" }
    }

    # ---- calculated table for the waterfall
    foreach ($t in $spec.tables) {
        if ($model.Tables.Contains($t.name)) { $model.Tables.Remove($t.name) | Out-Null }
        $tbl = New-Object Microsoft.AnalysisServices.Tabular.Table; $tbl.Name = $t.name
        $p = New-Object Microsoft.AnalysisServices.Tabular.Partition; $p.Name = $t.name
        $src = New-Object Microsoft.AnalysisServices.Tabular.CalculatedPartitionSource; $src.Expression = $t.expression
        $p.Source = $src; $tbl.Partitions.Add($p)
        $step = New-Object Microsoft.AnalysisServices.Tabular.CalculatedTableColumn
        $step.Name = "Step"; $step.SourceColumn = "[Step]"; $step.DataType = [Microsoft.AnalysisServices.Tabular.DataType]::String
        $step.IsNameInferred = $true; $step.IsDataTypeInferred = $true
        $ord = New-Object Microsoft.AnalysisServices.Tabular.CalculatedTableColumn
        $ord.Name = "Order"; $ord.SourceColumn = "[Order]"; $ord.DataType = [Microsoft.AnalysisServices.Tabular.DataType]::Int64
        $ord.IsNameInferred = $true; $ord.IsDataTypeInferred = $true
        $ord.SummarizeBy = [Microsoft.AnalysisServices.Tabular.AggregateFunction]::None; $ord.IsHidden = $true
        $tbl.Columns.Add($step); $tbl.Columns.Add($ord)
        $step.SortByColumn = $ord
        $model.Tables.Add($tbl)
    }

    # ---- calculated column(s)
    foreach ($c in $spec.columns) {
        $tbl = $model.Tables[$c.table]
        if ($tbl.Columns.Contains($c.name)) { $tbl.Columns.Remove($c.name) | Out-Null }
        $col = New-Object Microsoft.AnalysisServices.Tabular.CalculatedColumn
        $col.Name = $c.name; $col.Expression = $c.expression
        $tbl.Columns.Add($col)
    }

    # year and month numbers are labels, not amounts
    foreach ($n in "year", "month") {
        $col = $model.Tables["dim_date"].Columns.Find($n)
        if ($col) { $col.SummarizeBy = [Microsoft.AnalysisServices.Tabular.AggregateFunction]::None }
    }

    $model.SaveChanges() | Out-Null
    foreach ($t in $spec.tables) { $model.Tables[$t.name].RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Calculate) }
    foreach ($c in $spec.columns) { $model.Tables[$c.table].RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Calculate) }
    $model.SaveChanges() | Out-Null
    "measures added: $added, updated: $updated; tables: $($spec.tables.Count); columns: $($spec.columns.Count)"
}
finally { $server.Disconnect() }
