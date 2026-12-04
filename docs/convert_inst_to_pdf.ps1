$docPath = "C:\Users\fredd\Desktop\INSTRUMENTOS_DE_RECOLECCION_DE_DATOS_UJGH_2026.docx"
$pdfPath = "C:\Users\fredd\Desktop\INSTRUMENTOS_DE_RECOLECCION_DE_DATOS_UJGH_2026.pdf"

try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $doc = $word.Documents.Open($docPath)
    $doc.SaveAs([ref]$pdfPath, [ref]17)
    $doc.Close([ref]$false)
    $word.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
    Write-Host "PDF de Instrumentos generado exitosamente:" (Test-Path $pdfPath)
} catch {
    Write-Host "Error en COM:" $_.Exception.Message
}
