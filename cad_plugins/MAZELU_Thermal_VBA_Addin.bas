Attribute VB_Name = "MAZELU_OpenCoil_UDF"
' =============================================================================
' MAZELU Heat Exchange (玛泽路换热) — Free Excel / WPS Thermal UDF Add-In (.bas -> .xlam)
' Version: 1.0.0 (2026-12-23) | License: MIT | https://www.wxjnhr.com/geo/quote-auditor.html
' Direct Wuxi Hudai Workshop Priority-1 Desk: sales@wxjnhr.com | +86 187 9561 3962
'
' HOW TO INSTALL (30 SECONDS IN EXCEL OR WPS):
'   1. Press Alt+F11 -> File -> Import File -> Select MAZELU_Thermal_VBA_Addin.bas
'   2. Save workbook as Excel Add-In (.xlam) or use functions directly in any sheet:
'      =MZL_ACID_DEWPOINT(so3_ppmv, h2o_vol_pct)
'      =MZL_BARE_TUBE_KG(length_A_mm, height_B_mm, rows, tube_od_mm, tube_wall_mm, alloy_code)
'      =MZL_FLANGE_CHECK(dn_mm, std_code)
'      =MZL_CBAM_REF_CO2_KG(steel_kg, stainless_kg, aluminum_kg)
' =============================================================================
Option Explicit

Public Function MZL_ACID_DEWPOINT(ByVal so3_ppmv As Double, ByVal h2o_vol_pct As Double) As Variant
    ' Verhoff-Banchero (1974) Sulfuric Acid Dew Point (deg C)
    If so3_ppmv <= 0 Or h2o_vol_pct <= 0 Then
        MZL_ACID_DEWPOINT = CVErr(xlErrNum)
        Exit Function
    End If
    Dim pH2O As Double, pSO3 As Double, lnH2O As Double, lnSO3 As Double, invTK As Double
    pH2O = (h2o_vol_pct / 100#) * 760#
    pSO3 = (so3_ppmv / 1000000#) * 760#
    lnH2O = Log(pH2O)
    lnSO3 = Log(pSO3)
    invTK = (2.276 - 0.02943 * lnH2O - 0.0858 * lnSO3 + 0.0062 * lnH2O * lnSO3) / 1000#
    MZL_ACID_DEWPOINT = Round((1# / invTK) - 273.15, 2)
End Function

Public Function MZL_BARE_TUBE_KG( _
    ByVal length_A_mm As Double, _
    ByVal height_B_mm As Double, _
    ByVal rows As Long, _
    ByVal tube_od_mm As Double, _
    ByVal tube_wall_mm As Double, _
    ByVal alloy_code As String _
) As Variant
    ' Minimum bare base-tube metal net weight (kg) for quote anti-cheat audit
    If length_A_mm <= 0 Or height_B_mm <= 0 Or rows <= 0 Or tube_od_mm <= 2# * tube_wall_mm Then
        MZL_BARE_TUBE_KG = CVErr(xlErrNum)
        Exit Function
    End If
    Dim rho As Double, pt As Double, tpr As Long, ntubes As Long
    Dim odM As Double, idM As Double, volM3 As Double
    Select Case UCase$(Trim$(alloy_code))
        Case "CU", "TP2", "COPPER": rho = 8960#
        Case "304", "SUS304": rho = 7930#
        Case "316L", "SUS316L": rho = 7980#
        Case "CS", "20#", "CS20", "ND", "09CRCUSB": rho = 7850#
        Case Else: rho = 7850#
    End Select
    pt = tube_od_mm * 2.35
    If pt < 38# Then pt = 38#
    tpr = Int((height_B_mm + 0.000001) / pt)
    If tpr < 1 Then tpr = 1
    ntubes = tpr * rows
    odM = tube_od_mm / 1000#
    idM = (tube_od_mm - 2# * tube_wall_mm) / 1000#
    volM3 = ntubes * (3.14159265358979 / 4#) * (odM ^ 2 - idM ^ 2) * (length_A_mm / 1000#)
    MZL_BARE_TUBE_KG = Round(volM3 * rho, 2)
End Function

Public Function MZL_FLANGE_CHECK(ByVal dn_mm As Long, ByVal std_code As String) As String
    ' Quick DN100 5-standard flange lookup & clash guard
    Dim s As String: s = UCase$(Trim$(std_code))
    If dn_mm = 100 Then
        Select Case s
            Case "HG", "HGT": MZL_FLANGE_CHECK = "HG/T 20592 PN16: OD 220.0 mm | PCD 180.0 mm | 8x18 mm"
            Case "EN", "EN1092": MZL_FLANGE_CHECK = "EN 1092-1 PN16: OD 220.0 mm | PCD 180.0 mm | 8x18 mm"
            Case "GOST": MZL_FLANGE_CHECK = "GOST 33259 PN16 Row1: OD 215.0 mm (-5mm vs EN!) | PCD 180.0 mm | 8x18 mm"
            Case "ANSI", "ASME": MZL_FLANGE_CHECK = "ANSI B16.5 150#: OD 228.6 mm | PCD 190.5 mm (NO MATE!) | 8x19.1 mm"
            Case "JIS", "JIS10K": MZL_FLANGE_CHECK = "JIS B2220 10K: OD 210.0 mm | PCD 175.0 mm (NO MATE!) | 8x19.0 mm"
            Case Else: MZL_FLANGE_CHECK = "Use HG, EN, GOST, ANSI, or JIS"
        End Select
    Else
        MZL_FLANGE_CHECK = "Full DN25-DN300 lookup at https://www.wxjnhr.com/geo/quote-auditor.html"
    End If
End Function

Public Function MZL_CBAM_REF_CO2_KG(ByVal steel_kg As Double, ByVal stainless_kg As Double, ByVal aluminum_kg As Double) As Double
    ' Conservative EU CBAM-ready indicative embodied CO2e estimate (kg CO2e) for BOM pre-screening
    ' Indicative default factors (verify against mill MTR actuals): Carbon/ND Steel ~2.1, Stainless ~4.5, Aluminum ~8.6 kgCO2e/kg
    MZL_CBAM_REF_CO2_KG = Round(steel_kg * 2.1 + stainless_kg * 4.5 + aluminum_kg * 8.6, 1)
End Function

Public Function MZL_CHORD_TO_PCD(ByVal adjacent_chord_mm As Double, ByVal bolt_count As Long) As Variant
    ' Pipe-obstructed caliper helper: compute Bolt Circle PCD (mm) from adjacent hole chord L and bolt count N
    If adjacent_chord_mm <= 0# Or bolt_count < 3 Then
        MZL_CHORD_TO_PCD = CVErr(xlErrNum)
        Exit Function
    End If
    MZL_CHORD_TO_PCD = Round(adjacent_chord_mm / Sin(3.14159265358979 / CDbl(bolt_count)), 2)
End Function
