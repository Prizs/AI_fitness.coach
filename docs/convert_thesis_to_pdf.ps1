$docPath = "C:\Users\fredd\Desktop\TESIS_FINAL_IMPECABLE_SIN_ERRORES_2026.docx"
$pdfPath = "C:\Users\fredd\Desktop\TESIS_FINAL_IMPECABLE_SIN_ERRORES_2026.pdf"

try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $doc = $word.Documents.Open($docPath)
    $doc.SaveAs([ref]$pdfPath, [ref]17)
    $doc.Close([ref]$false)
    $word.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
    Write-Host "PDF generado exitosamente:" (Test-Path $pdfPath)
} catch {
    Write-Host "Error en COM:" $_.Exception.Message
}
