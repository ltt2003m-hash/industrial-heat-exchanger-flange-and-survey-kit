;;; ============================================================================
;;; MAZELU Heat Exchange (玛泽路换热) — OpenCoil AutoCAD / ZWCAD / BricsCAD Plugin
;;; Version: 1.0.1 | License: MIT (100% Free, Zero Login)
;;; Official Portal: https://www.wxjnhr.com/geo/quote-auditor.html
;;; Direct Engineering Desk (Wuxi Hudai Workshop Priority-1): sales@wxjnhr.com | +86 187 9561 3962
;;; Open Supply Hub Workshop ID: CN2026350XWG1S6 | REFERENCE ONLY - NOT FOR FABRICATION
;;;
;;; INSTALL (10 SECONDS):
;;;   1. In AutoCAD / ZWCAD / BricsCAD, type APPLOAD and select MAZELU_OpenCoil_AutoCAD.lsp
;;;   2. Run command: MZLFLANGE5  -> Draw DN25-DN300 reference bolt patterns in mm (or ALL-5 Clash Overlay!)
;;;   3. Run command: MZLCOIL     -> Draw 1:1 mm A x B x C x D Coil Elevation with O(0,0) Anti-Mirror Datum
;;;   4. Run command: MZLWEIGHT   -> Instant Bare-Core Minimum Metal Weight Anti-Cheat Check in Command Line
;;; ============================================================================

(defun mzl:deg2rad (d) (* pi (/ d 180.0)))

(defun mzl:ensure-layer (lname color)
  (if (not (tblsearch "LAYER" lname))
    (command "_.-LAYER" "_M" lname "_C" (itoa color) lname "")
  )
)

;; 5-Standard Flange Table: (DN . ((STD OD PCD N HOLE COLOR) ...))
;; Standards: HG (HG/T 20592 PN16), EN (EN 1092-1 PN16), GOST (GOST 33259 Row1), ANSI (B16.5 150#), JIS (B2220 10K)
(setq *MZL-FLANGE-DB*
  '(
    (25  . (("HG"   115.0  85.0  4 14.0 5) ("EN"   115.0  85.0  4 14.0 7) ("GOST" 115.0  85.0  4 14.0 1) ("ANSI" 108.0  79.4  4 15.9 30) ("JIS" 125.0  90.0  4 19.0 3)))
    (32  . (("HG"   140.0 100.0  4 18.0 5) ("EN"   140.0 100.0  4 18.0 7) ("GOST" 135.0 100.0  4 18.0 1) ("ANSI" 117.5  88.9  4 15.9 30) ("JIS" 135.0 100.0  4 19.0 3)))
    (40  . (("HG"   150.0 110.0  4 18.0 5) ("EN"   150.0 110.0  4 18.0 7) ("GOST" 145.0 110.0  4 18.0 1) ("ANSI" 127.0  98.4  4 15.9 30) ("JIS" 140.0 105.0  4 19.0 3)))
    (50  . (("HG"   165.0 125.0  4 18.0 5) ("EN"   165.0 125.0  4 18.0 7) ("GOST" 160.0 125.0  4 18.0 1) ("ANSI" 152.4 120.7  4 19.1 30) ("JIS" 155.0 120.0  4 19.0 3)))
    (65  . (("HG"   185.0 145.0  4 18.0 5) ("EN"   185.0 145.0  8 18.0 7) ("GOST" 180.0 145.0  4 18.0 1) ("ANSI" 177.8 139.7  4 19.1 30) ("JIS" 175.0 140.0  4 19.0 3)))
    (80  . (("HG"   200.0 160.0  8 18.0 5) ("EN"   200.0 160.0  8 18.0 7) ("GOST" 195.0 160.0  8 18.0 1) ("ANSI" 190.5 152.4  4 19.1 30) ("JIS" 185.0 150.0  8 19.0 3)))
    (100 . (("HG"   220.0 180.0  8 18.0 5) ("EN"   220.0 180.0  8 18.0 7) ("GOST" 215.0 180.0  8 18.0 1) ("ANSI" 228.6 190.5  8 19.1 30) ("JIS" 210.0 175.0  8 19.0 3)))
    (125 . (("HG"   250.0 210.0  8 18.0 5) ("EN"   250.0 210.0  8 18.0 7) ("GOST" 245.0 210.0  8 18.0 1) ("ANSI" 254.0 215.9  8 22.4 30) ("JIS" 250.0 210.0  8 23.0 3)))
    (150 . (("HG"   285.0 240.0  8 22.0 5) ("EN"   285.0 240.0  8 22.0 7) ("GOST" 280.0 240.0  8 22.0 1) ("ANSI" 279.4 241.3  8 22.4 30) ("JIS" 280.0 240.0  8 23.0 3)))
    (200 . (("HG"   340.0 295.0 12 22.0 5) ("EN"   340.0 295.0 12 22.0 7) ("GOST" 335.0 295.0 12 22.0 1) ("ANSI" 342.9 298.5  8 22.4 30) ("JIS" 330.0 290.0 12 23.0 3)))
    (250 . (("HG"   405.0 355.0 12 26.0 5) ("EN"   405.0 355.0 12 26.0 7) ("GOST" 405.0 355.0 12 26.0 1) ("ANSI" 406.4 362.0 12 25.4 30) ("JIS" 400.0 355.0 12 25.0 3)))
    (300 . (("HG"   460.0 410.0 12 26.0 5) ("EN"   460.0 410.0 12 26.0 7) ("GOST" 460.0 410.0 12 26.0 1) ("ANSI" 482.6 431.8 12 25.4 30) ("JIS" 445.0 400.0 16 25.0 3)))
  )
)

(defun mzl:draw-single-flange (pt dn rec seen / std od pcd nb hd col lname cx cy k ang bx by)
  (setq std (nth 0 rec)
        od  (nth 1 rec)
        pcd (nth 2 rec)
        nb  (nth 3 rec)
        hd  (nth 4 rec)
        col (nth 5 rec)
        cx  (car pt)
        cy  (cadr pt)
        lname (strcat "MZL_FLANGE_" std))
  (mzl:ensure-layer lname col)
  (setvar "CLAYER" lname)
  ;; Plot each distinct OD and bolt pattern only once. PCD is not a contour.
  (if (not (member od seen))
    (progn (command "_.CIRCLE" pt (/ od 2.0)) (setq seen (cons od seen))))
  (setq k (if (member (list pcd nb hd) seen) nb 0))
  (setq seen (cons (list pcd nb hd) seen))
  (while (< k nb)
    (setq ang (+ (* (/ (* 2.0 pi) nb) k) (/ pi nb))
          bx  (+ cx (* (/ pcd 2.0) (cos ang)))
          by  (+ cy (* (/ pcd 2.0) (sin ang))))
    (command "_.CIRCLE" (list bx by 0.0) (/ hd 2.0))
    (setq k (1+ k))
  )
  (princ (strcat "\n  [REF] DN" (itoa dn) " " std " | OD=" (rtos od 2 1) "mm | PCD=" (rtos pcd 2 1) "mm | " (itoa nb) "x" (rtos hd 2 1) "mm"))
  seen
)

(defun mzl:note (pt ax offset msg / pos)
  (setq pos (list (- (car pt) ax) (- (cadr pt) (* ax offset)) 0.0))
  (entmake (list '(0 . "TEXT") '(8 . "MZL_TEXT") '(62 . 1)
                 (cons 10 (trans pos 1 0)) (cons 40 (* ax 0.044)) (cons 1 msg)))
)

;;; Command 1: MZLFLANGE5 — Draw DN25-DN300 reference bolt patterns in mm or Clash Overlay
(defun C:MZLFLANGE5 (/ oldosm oldlay dn std entry recs pt maxod ax seen)
  (setq oldosm (getvar "OSMODE")
        oldlay (getvar "CLAYER"))
  (setvar "OSMODE" 0)
  (initget "25 32 40 50 65 80 100 125 150 200 250 300")
  (setq dn (getkword "\nSelect DN [25/32/40/50/65/80/100/125/150/200/250/300] <100>: "))
  (if (not dn) (setq dn "100"))
  (setq dn (atoi dn))
  (initget "ALL HG EN GOST ANSI JIS")
  (setq std (getkword "\nSelect Standard [ALL/HG/EN/GOST/ANSI/JIS] <ALL>: "))
  (if (not std) (setq std "ALL"))
  (setq pt (getpoint "\nSpecify flange center point <0,0>: "))
  (if (not pt) (setq pt '(0.0 0.0 0.0)))

  (setq entry (assoc dn *MZL-FLANGE-DB*))
  (if (not entry)
    (princ "\n[ERROR] Unsupported DN.")
    (progn
      (setq recs (cdr entry))
      (mzl:ensure-layer "MZL_CENTER" 8)
      (setvar "CLAYER" "MZL_CENTER")
      (setq maxod (apply 'max (mapcar 'cadr recs))
            ax (* maxod 0.62))
      (command "_.LINE" (list (- (car pt) ax) (cadr pt) 0.0) (list (+ (car pt) ax) (cadr pt) 0.0) "")
      (command "_.LINE" (list (car pt) (- (cadr pt) ax) 0.0) (list (car pt) (+ (cadr pt) ax) 0.0) "")
      (setq seen nil)

      (foreach rec recs
        (if (or (= std "ALL") (= std (car rec)))
          (setq seen (mzl:draw-single-flange pt dn rec seen))
        )
      )
      (mzl:ensure-layer "MZL_TEXT" 7)
      (setvar "CLAYER" "MZL_TEXT")
      (mzl:note pt ax 1.09 "REFERENCE ONLY - NOT FOR FABRICATION / NO CUTTING")
      (mzl:note pt ax 1.17 "\\U+4EC5\\U+4F9B\\U+53C2\\U+8003\\U+FF0C\\U+7981\\U+6B62\\U+5236\\U+9020\\U+53CA\\U+4E0B\\U+6599\\U+FF0C\\U+5185\\U+5B54\\U+672A\\U+5B9A")
      (mzl:note pt ax 1.25 (strcat "DN" (itoa dn) " (" std ") mm | DN IS NOMINAL. VERIFY BORE AND FACE."))
      (mzl:note pt ax 1.33 "PCD NOT DRAWN. CHECK CLOCKING. COINCIDENT PATTERNS SHARED.")
      (mzl:note pt ax 1.41 "MAZELU Heat Exchange | sales@wxjnhr.com")
      (if (= dn 65) (mzl:note pt ax 1.49 "DN65: CHECK 4 OR 8 HOLES. EN PN16 TABLE SHOWS 8."))
      (princ "\n[MAZELU Heat Exchange] NOT FOR FABRICATION. Confirm drilling and bore from the approved drawing.")
    )
  )
  (setvar "OSMODE" oldosm)
  (setvar "CLAYER" oldlay)
  (princ)
)

;;; Command 2: MZLCOIL — Draw 1:1 mm A x B x C x D No-Drawing Coil Elevation + O(0,0) Anti-Mirror Datum
(defun C:MZLCOIL (/ oldosm oldlay pt A B C D hand x0 y0 hx hy1 hy2 sideX)
  (setq oldosm (getvar "OSMODE")
        oldlay (getvar "CLAYER"))
  (setvar "OSMODE" 0)
  (setq A (getreal "\nEnter Casing Length A (mm) <1500>: ")) (if (not A) (setq A 1500.0))
  (setq B (getreal "\nEnter Casing Height B (mm) <800>: "))  (if (not B) (setq B 800.0))
  (setq C (getreal "\nEnter Casing Depth C (mm) <220>: "))   (if (not C) (setq C 220.0))
  (setq D (getreal "\nEnter Nozzle Center Distance D (mm) <560>: ")) (if (not D) (setq D 560.0))
  (if (or (<= A 0.0) (<= B 0.0) (<= C 0.0) (<= D 0.0) (>= D B))
    (progn
      (princ "\n[ERROR] Require A > 0, B > 0, C > 0, and 0 < D < B!")
      (setvar "OSMODE" oldosm)
      (setvar "CLAYER" oldlay)
      (exit)
    )
  )
  (initget "RH LH")
  (setq hand (getkword "\nConnection Handing FACING AIRFLOW [RH/LH] <RH>: "))
  (if (not hand) (setq hand "RH"))
  (setq pt (getpoint "\nPick bottom-left Datum O(0,0) facing airflow <0,0>: "))
  (if (not pt) (setq pt '(0.0 0.0 0.0)))

  (setq x0 (car pt) y0 (cadr pt))
  (mzl:ensure-layer "MZL_CASING" 7)
  (mzl:ensure-layer "MZL_NOZZLE" 1)
  (mzl:ensure-layer "MZL_DATUM"  3)
  (mzl:ensure-layer "MZL_TEXT"   2)

  ;; Front Elevation (Facing Airflow)
  (setvar "CLAYER" "MZL_CASING")
  (command "_.RECTANG" (list x0 y0 0.0) (list (+ x0 A) (+ y0 B) 0.0))
  (command "_.RECTANG" (list (+ x0 45.0) (+ y0 45.0) 0.0) (list (- (+ x0 A) 45.0) (- (+ y0 B) 45.0) 0.0))

  ;; Datum O(0,0) marker at bottom-left facing airflow
  (setvar "CLAYER" "MZL_DATUM")
  (command "_.CIRCLE" (list x0 y0 0.0) 18.0)
  (command "_.LINE" (list (- x0 35.0) y0 0.0) (list (+ x0 35.0) y0 0.0) "")
  (command "_.LINE" (list x0 (- y0 35.0) 0.0) (list x0 (+ y0 35.0) 0.0) "")

  ;; Header Nozzles (LH or RH facing airflow)
  (setvar "CLAYER" "MZL_NOZZLE")
  (setq hy1 (+ y0 (/ (- B D) 2.0))
        hy2 (+ hy1 D))
  (if (= hand "RH")
    (progn
      (setq hx (+ x0 A))
      (command "_.RECTANG" (list hx (- hy1 25.0) 0.0) (list (+ hx 110.0) (+ hy1 25.0) 0.0))
      (command "_.RECTANG" (list hx (- hy2 25.0) 0.0) (list (+ hx 110.0) (+ hy2 25.0) 0.0))
    )
    (progn
      (setq hx x0)
      (command "_.RECTANG" (list (- hx 110.0) (- hy1 25.0) 0.0) (list hx (+ hy1 25.0) 0.0))
      (command "_.RECTANG" (list (- hx 110.0) (- hy2 25.0) 0.0) (list hx (+ hy2 25.0) 0.0))
    )
  )

  ;; Side Elevation (Depth C)
  (setvar "CLAYER" "MZL_CASING")
  (setq sideX (+ x0 A 260.0))
  (command "_.RECTANG" (list sideX y0 0.0) (list (+ sideX C) (+ y0 B) 0.0))

  ;; Engineering Title Block Annotation
  (setvar "CLAYER" "MZL_TEXT")
  (command "_.TEXT" (list x0 (- y0 70.0) 0.0) 24.0 0
    (strcat "DATUM O(0,0) FACING AIRFLOW | A=" (rtos A 2 0) " x B=" (rtos B 2 0) " x C=" (rtos C 2 0) " mm | D=" (rtos D 2 0) " mm | " hand))
  (command "_.TEXT" (list x0 (- y0 110.0) 0.0) 18.0 0
    "MAZELU Heat Exchange (REFERENCE ONLY - NOT FOR FABRICATION) | Audit & Quote: https://www.wxjnhr.com/geo/quote-auditor.html | sales@wxjnhr.com")

  (princ (strcat "\n[MAZELU Heat Exchange OpenCoil] Coil envelope " (rtos A 2 0) "x" (rtos B 2 0) "x" (rtos C 2 0) " mm (" hand ") drawn cleanly."))
  (setvar "OSMODE" oldosm)
  (setvar "CLAYER" oldlay)
  (princ)
)

;;; Command 3: MZLWEIGHT — Command-Line Bare-Core Minimum Metal Weight Anti-Cheat Check
(defun C:MZLWEIGHT (/ A B rows fpi tod tw mat rho tpr ntubes tlen tid vol_t mass_t)
  (setq A    (getreal "\nCoil Length A (mm) <1500>: "))  (if (not A) (setq A 1500.0))
  (setq B    (getreal "\nCoil Height B (mm) <1000>: "))  (if (not B) (setq B 1000.0))
  (setq rows (getint  "\nTube Rows <6>: "))              (if (not rows) (setq rows 6))
  (setq tod  (getreal "\nTube OD (mm) <25.0>: "))        (if (not tod) (setq tod 25.0))
  (setq tw   (getreal "\nTube Wall (mm) <2.0>: "))       (if (not tw) (setq tw 2.0))
  (initget "CU 304 316L CS20 ND")
  (setq mat  (getkword "\nTube Alloy [CU/304/316L/CS20/ND] <ND>: "))
  (if (not mat) (setq mat "ND"))
  (if (or (<= A 0.0) (<= B 0.0) (< rows 1) (<= tod 0.0) (<= tw 0.0) (>= (* 2.0 tw) tod))
    (progn (princ "\n[ERROR] Require A > 0, B > 0, rows >= 1, and Tube OD > 2 x Wall Thickness!") (exit))
  )
  (setq rho (cond ((= mat "CU") 8960.0) ((= mat "304") 7930.0) ((= mat "316L") 7980.0) (T 7850.0)))
  (setq tpr (max 1 (fix (/ (+ B 1e-6) (max 38.0 (* tod 2.35)))))
        ntubes (* tpr rows)
        tlen (* ntubes (/ A 1000.0))
        tid (- tod (* 2.0 tw))
        vol_t (* (/ pi 4.0) (- (expt (/ tod 1000.0) 2) (expt (/ tid 1000.0) 2)) tlen)
        mass_t (* vol_t rho))
  (princ (strcat "\n=========================================================="
                 "\n[MAZELU Heat Exchange Bare-Core Anti-Cheat Audit]"
                 "\n  Alloy=" mat " | Tubes=" (itoa ntubes) " (" (itoa tpr) "/row x " (itoa rows) " rows)"
                 "\n  Total Base Tube Length=" (rtos tlen 2 2) " m"
                 "\n  Minimum Bare Base-Tube Weight=" (rtos mass_t 2 2) " kg | Saw Cut Length=" (rtos (+ A 37.0) 2 1) " mm x " (itoa ntubes) " pcs | Return U-Bends=" (itoa (- ntubes tpr))
                 "\n  Full Thermal + Dew-Point + CBAM Audit: https://www.wxjnhr.com/geo/quote-auditor.html"
                 "\n=========================================================="))
  (princ)
)

(princ "\n[MAZELU Heat Exchange OpenCoil AutoCAD Plugin v1.0.1 Loaded] Commands: MZLFLANGE5 | MZLCOIL | MZLWEIGHT | https://www.wxjnhr.com/\n")
(princ)
