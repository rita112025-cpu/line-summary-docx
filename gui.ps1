Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()

$root = (Get-Location).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
$app = Join-Path $root 'app.py'

$form = New-Object System.Windows.Forms.Form
$form.Text = 'LINE 對話摘要 DOCX'
$form.Size = [System.Drawing.Size]::new(780, 540)
$form.StartPosition = 'CenterScreen'
$form.Font = [System.Drawing.Font]::new('Microsoft JhengHei UI', 10)

function Add-Label($text, $x, $y, $width=130) {
    $c = New-Object System.Windows.Forms.Label
    $c.Text = $text; $c.Location = [System.Drawing.Point]::new($x,$y)
    $c.Size = [System.Drawing.Size]::new($width,28); [void]$form.Controls.Add($c)
    return $c
}
function Add-TextBox($x, $y, $width=480) {
    $c = New-Object System.Windows.Forms.TextBox
    $c.Location = [System.Drawing.Point]::new($x,$y)
    $c.Size = [System.Drawing.Size]::new($width,28); [void]$form.Controls.Add($c); return $c
}
function Add-Button($text, $x, $y, $width=100) {
    $c = New-Object System.Windows.Forms.Button
    $c.Text = $text; $c.Location = [System.Drawing.Point]::new($x,$y)
    $c.Size = [System.Drawing.Size]::new($width,31); [void]$form.Controls.Add($c); return $c
}

$title = Add-Label 'LINE 對話摘要 DOCX' 22 18 400
$title.Font = [System.Drawing.Font]::new('Microsoft JhengHei UI', 17, [System.Drawing.FontStyle]::Bold)
Add-Label '匯入 LINE TXT' 22 70
$inputBox = Add-TextBox 155 68
$inputButton = Add-Button '瀏覽…' 645 66 90
Add-Label '匯出 Word DOCX' 22 112
$outputBox = Add-TextBox 155 110
$outputButton = Add-Button '另存為…' 645 108 90

$fake = New-Object System.Windows.Forms.CheckBox
$fake.Text = '測試模式（FakeSummarizer，不連線、不需要 API Key）'
$fake.Location = [System.Drawing.Point]::new(22,153)
$fake.Size = [System.Drawing.Size]::new(500,30); $fake.Checked = $true; [void]$form.Controls.Add($fake)

$group = New-Object System.Windows.Forms.GroupBox
$group.Text = '正式 AI 摘要設定（不寫入檔案）'
$group.Location = [System.Drawing.Point]::new(22,190)
$group.Size = [System.Drawing.Size]::new(713,145); [void]$form.Controls.Add($group)
function Add-GroupField($label, $y, $secret=$false) {
    $l = New-Object System.Windows.Forms.Label
    $l.Text = $label; $l.Location = [System.Drawing.Point]::new(15,$y)
    $l.Size = [System.Drawing.Size]::new(110,25); [void]$group.Controls.Add($l)
    $t = New-Object System.Windows.Forms.TextBox
    $t.Location = [System.Drawing.Point]::new(125,($y - 3))
    $t.Size = [System.Drawing.Size]::new(565,27); $t.UseSystemPasswordChar = $secret
    [void]$group.Controls.Add($t); return $t
}
$keyBox = Add-GroupField 'API Key' 28 $true
$urlBox = Add-GroupField 'Base URL' 65
$modelBox = Add-GroupField 'Model' 102
$keyBox.Text = $env:LLM_API_KEY; $urlBox.Text = $env:LLM_BASE_URL; $modelBox.Text = $env:LLM_MODEL

$run = Add-Button '產生 DOCX' 22 355 120
$folder = Add-Button '開啟輸出資料夾' 152 355 150
$status = Add-Label '請選擇 LINE 匯出的 TXT 檔案。' 22 405 713
$status.Height = 65

$toggle = {
    $enabled = -not $fake.Checked
    $keyBox.Enabled = $enabled; $urlBox.Enabled = $enabled; $modelBox.Enabled = $enabled
}
$fake.Add_CheckedChanged($toggle); & $toggle

$inputButton.Add_Click({
    $d = New-Object System.Windows.Forms.OpenFileDialog
    $d.Filter = '文字檔 (*.txt)|*.txt|所有檔案 (*.*)|*.*'
    if ($d.ShowDialog() -eq 'OK') {
        $inputBox.Text = $d.FileName
        if (-not $outputBox.Text) {
            $name = [IO.Path]::GetFileNameWithoutExtension($d.FileName) + '_summary.docx'
            $outputBox.Text = Join-Path (Join-Path $root 'output') $name
        }
    }
})
$outputButton.Add_Click({
    $d = New-Object System.Windows.Forms.SaveFileDialog
    $d.Filter = 'Word 文件 (*.docx)|*.docx'; $d.DefaultExt = 'docx'
    if ($d.ShowDialog() -eq 'OK') { $outputBox.Text = $d.FileName }
})
$folder.Add_Click({
    $path = if ($outputBox.Text) { Split-Path -Parent $outputBox.Text } else { Join-Path $root 'output' }
    [IO.Directory]::CreateDirectory($path) | Out-Null
    Start-Process explorer.exe -ArgumentList $path
})
$run.Add_Click({
    if (-not $inputBox.Text) { [Windows.Forms.MessageBox]::Show('請先選擇 LINE TXT。','缺少輸入'); return }
    if (-not $outputBox.Text) { [Windows.Forms.MessageBox]::Show('請指定 DOCX 匯出位置。','缺少輸出'); return }
    if (-not $fake.Checked -and (-not $keyBox.Text -or -not $urlBox.Text -or -not $modelBox.Text)) {
        [Windows.Forms.MessageBox]::Show('正式模式需要 API Key、Base URL 與 Model。','設定不完整'); return
    }
    $run.Enabled = $false; $status.Text = '處理中，請稍候…'; $form.Refresh()
    $env:LLM_API_KEY = $keyBox.Text; $env:LLM_BASE_URL = $urlBox.Text; $env:LLM_MODEL = $modelBox.Text
    $arguments = @($app, $inputBox.Text, '--output', $outputBox.Text)
    if ($fake.Checked) { $arguments += '--fake' }
    $result = & $python @arguments 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
        $status.Text = "完成：$($outputBox.Text)`r`n$result"
        [Windows.Forms.MessageBox]::Show("DOCX 已產生：`r`n$($outputBox.Text)",'完成')
    } else {
        $status.Text = "失敗：$result"
        [Windows.Forms.MessageBox]::Show($result,'產生失敗')
    }
    $run.Enabled = $true
})

if (-not (Test-Path $python)) {
    [Windows.Forms.MessageBox]::Show('找不到 .venv，請先依 README.md 完成安裝。','無法啟動')
} else {
    [void]$form.ShowDialog()
}
