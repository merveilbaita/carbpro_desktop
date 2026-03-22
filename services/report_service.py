import os
import sys
from datetime import datetime
from database.db_manager import get_all_operations, get_totaux_mensuels, get_parametre


def _get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


REPORTS_DIR = os.path.join(_get_base_dir(), "rapports")


def ensure_reports_dir():
    os.makedirs(REPORTS_DIR, exist_ok=True)


def generer_rapport_pdf(mois, annee):
    """Génère un rapport PDF mensuel."""
    ensure_reports_dir()
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph,
            Spacer, HRFlowable
        )
        from reportlab.lib.units import cm

        nom_entreprise = get_parametre("nom_entreprise") or "Mon Entreprise"
        unite = get_parametre("unite") or "litres"
        operations = get_all_operations(mois, annee)
        entrees, sorties = get_totaux_mensuels(mois, annee)

        mois_noms = ["", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
                     "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
        nom_mois = mois_noms[int(mois)]

        filename = f"rapport_{annee}_{int(mois):02d}.pdf"
        filepath = os.path.join(REPORTS_DIR, filename)

        doc = SimpleDocTemplate(filepath, pagesize=A4,
                                rightMargin=2*cm, leftMargin=2*cm,
                                topMargin=2*cm, bottomMargin=2*cm)

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title', parent=styles['Title'],
                                     fontSize=18, textColor=colors.HexColor('#1a3a5c'),
                                     spaceAfter=6)
        subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'],
                                        fontSize=12, textColor=colors.HexColor('#2d7dd2'),
                                        spaceAfter=4)
        normal_style = styles['Normal']

        story = []

        # En-tête
        story.append(Paragraph(nom_entreprise, title_style))
        story.append(Paragraph(f"Rapport de Gestion du Carburant", subtitle_style))
        story.append(Paragraph(f"Période : {nom_mois} {annee}", normal_style))
        story.append(Paragraph(f"Généré le : {datetime.now().strftime('%d/%m/%Y à %H:%M')}", normal_style))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#2d7dd2')))
        story.append(Spacer(1, 0.5*cm))

        # Résumé
        story.append(Paragraph("Résumé du mois", subtitle_style))
        resume_data = [
            ["Indicateur", "Valeur"],
            ["Total Entrées", f"{entrees:.2f} {unite}"],
            ["Total Sorties", f"{sorties:.2f} {unite}"],
            ["Bilan Net", f"{entrees - sorties:.2f} {unite}"],
            ["Nombre d'opérations", str(len(operations))],
        ]
        if operations:
            stock_fin = operations[0]["stock_apres"]
            resume_data.append(["Stock final", f"{stock_fin:.2f} {unite}"])

        resume_table = Table(resume_data, colWidths=[8*cm, 8*cm])
        resume_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a3a5c')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f0f6ff')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#e8f1fb')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#ccddee')),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(resume_table)
        story.append(Spacer(1, 0.8*cm))

        # Détail des opérations
        story.append(Paragraph("Détail des opérations", subtitle_style))
        if operations:
            headers = ["Date", "Type", f"Quantité ({unite})", f"Stock après ({unite})", "Description"]
            table_data = [headers]
            for op in operations:
                type_label = "✓ Entrée" if op["type"] == "entree" else "↓ Sortie"
                table_data.append([
                    op["date"],
                    type_label,
                    f"{op['quantite']:.2f}",
                    f"{op['stock_apres']:.2f}",
                    (op["description"] or "")[:40]
                ])
            ops_table = Table(table_data, colWidths=[2.5*cm, 2.5*cm, 3*cm, 3*cm, 5.5*cm])
            ops_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a3a5c')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
                ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#ccddee')),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ]))
            # Colorer entrées/sorties
            for i, op in enumerate(operations, 1):
                color = colors.HexColor('#e8f5e9') if op["type"] == "entree" else colors.HexColor('#fce4e4')
                ops_table.setStyle(TableStyle([
                    ('BACKGROUND', (1, i), (1, i), color),
                ]))
            story.append(ops_table)
        else:
            story.append(Paragraph("Aucune opération ce mois.", normal_style))

        story.append(Spacer(1, 1*cm))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
        story.append(Paragraph(
            f"Document généré automatiquement par GestionCarburantPro — {datetime.now().strftime('%d/%m/%Y')}",
            ParagraphStyle('Footer', parent=normal_style, fontSize=8, textColor=colors.grey)
        ))

        doc.build(story)
        return filepath

    except ImportError as e:
        raise ImportError(f"ReportLab non disponible : {e}")


def generer_rapport_excel(mois=None, annee=None):
    """Génère un rapport Excel."""
    ensure_reports_dir()
    try:
        import openpyxl
        from openpyxl.styles import (
            Font, Fill, PatternFill, Alignment, Border, Side, numbers
        )
        from openpyxl.utils import get_column_letter
        from openpyxl.chart import BarChart, Reference

        nom_entreprise = get_parametre("nom_entreprise") or "Mon Entreprise"
        unite = get_parametre("unite") or "litres"
        operations = get_all_operations(mois, annee)

        if mois and annee:
            entrees, sorties = get_totaux_mensuels(mois, annee)
            mois_noms = ["", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
                         "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
            nom_mois = mois_noms[int(mois)]
            filename = f"export_{annee}_{int(mois):02d}.xlsx"
            titre_periode = f"{nom_mois} {annee}"
        else:
            entrees = sum(op["quantite"] for op in operations if op["type"] == "entree")
            sorties = sum(op["quantite"] for op in operations if op["type"] == "sortie")
            filename = f"export_complet_{datetime.now().strftime('%Y%m%d')}.xlsx"
            titre_periode = "Toutes les périodes"

        filepath = os.path.join(REPORTS_DIR, filename)
        wb = openpyxl.Workbook()

        # === Feuille 1 : Données ===
        ws = wb.active
        ws.title = "Opérations"

        # Styles
        blue_fill = PatternFill("solid", fgColor="1A3A5C")
        light_fill = PatternFill("solid", fgColor="E8F1FB")
        alt_fill = PatternFill("solid", fgColor="F5F9FF")
        green_fill = PatternFill("solid", fgColor="E8F5E9")
        red_fill = PatternFill("solid", fgColor="FCE4E4")
        border = Border(
            left=Side(style='thin', color='CCDDEE'),
            right=Side(style='thin', color='CCDDEE'),
            top=Side(style='thin', color='CCDDEE'),
            bottom=Side(style='thin', color='CCDDEE')
        )

        # Titre
        ws.merge_cells('A1:F1')
        ws['A1'] = f"{nom_entreprise} — Rapport Carburant — {titre_periode}"
        ws['A1'].font = Font(bold=True, size=14, color="1A3A5C")
        ws['A1'].alignment = Alignment(horizontal='center')
        ws.row_dimensions[1].height = 30

        ws.merge_cells('A2:F2')
        ws['A2'] = f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}"
        ws['A2'].font = Font(italic=True, size=10, color="888888")
        ws['A2'].alignment = Alignment(horizontal='center')

        # Résumé
        ws['A4'] = "RÉSUMÉ"
        ws['A4'].font = Font(bold=True, size=11, color="FFFFFF")
        ws['A4'].fill = blue_fill
        ws.merge_cells('A4:F4')
        ws['A4'].alignment = Alignment(horizontal='center')

        resume = [
            ("Total Entrées", entrees, unite),
            ("Total Sorties", sorties, unite),
            ("Bilan Net", entrees - sorties, unite),
            ("Nb Opérations", len(operations), ""),
        ]
        for i, (label, val, u) in enumerate(resume, 5):
            ws.cell(row=i, column=1, value=label).font = Font(bold=True)
            ws.cell(row=i, column=1).fill = light_fill
            ws.cell(row=i, column=2, value=f"{val:.2f} {u}" if isinstance(val, float) else val)
            ws.cell(row=i, column=1).border = border
            ws.cell(row=i, column=2).border = border

        # En-têtes tableau
        headers = ["ID", "Date", "Type", f"Quantité ({unite})", f"Stock après ({unite})", "Description"]
        header_row = 10
        for j, h in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=j, value=h)
            cell.font = Font(bold=True, color="FFFFFF", size=10)
            cell.fill = blue_fill
            cell.alignment = Alignment(horizontal='center')
            cell.border = border

        # Données
        for i, op in enumerate(operations, header_row + 1):
            fill = green_fill if op["type"] == "entree" else red_fill
            row_fill = light_fill if i % 2 == 0 else alt_fill
            data = [op["id"], op["date"],
                    "Entrée" if op["type"] == "entree" else "Sortie",
                    op["quantite"], op["stock_apres"], op.get("description", "")]
            for j, val in enumerate(data, 1):
                cell = ws.cell(row=i, column=j, value=val)
                cell.border = border
                cell.alignment = Alignment(horizontal='center')
                if j == 3:  # Type
                    cell.fill = fill
                    cell.font = Font(bold=True)
                else:
                    cell.fill = row_fill

        # Largeurs colonnes
        for col, width in zip(['A','B','C','D','E','F'], [6, 14, 12, 16, 16, 35]):
            ws.column_dimensions[col].width = width

        # === Feuille 2 : Résumé mensuel ===
        ws2 = wb.create_sheet("Résumé Mensuel")
        from database.db_manager import get_stats_12_mois
        stats = get_stats_12_mois()
        ws2['A1'] = "Statistiques 12 derniers mois"
        ws2['A1'].font = Font(bold=True, size=13, color="1A3A5C")
        ws2.merge_cells('A1:C1')

        ws2.cell(2, 1, "Mois").font = Font(bold=True, color="FFFFFF")
        ws2.cell(2, 1).fill = blue_fill
        ws2.cell(2, 2, "Entrées").font = Font(bold=True, color="FFFFFF")
        ws2.cell(2, 2).fill = blue_fill
        ws2.cell(2, 3, "Sorties").font = Font(bold=True, color="FFFFFF")
        ws2.cell(2, 3).fill = blue_fill

        for i, stat in enumerate(stats, 3):
            ws2.cell(i, 1, stat["mois"])
            ws2.cell(i, 2, stat["entrees"])
            ws2.cell(i, 3, stat["sorties"])

        for col in ['A','B','C']:
            ws2.column_dimensions[col].width = 18

        # Graphique
        if stats:
            chart = BarChart()
            chart.type = "col"
            chart.title = "Évolution Entrées / Sorties"
            chart.y_axis.title = unite
            data_ref = Reference(ws2, min_col=2, max_col=3, min_row=2, max_row=2+len(stats))
            cats = Reference(ws2, min_col=1, min_row=3, max_row=2+len(stats))
            chart.add_data(data_ref, titles_from_data=True)
            chart.set_categories(cats)
            chart.shape = 4
            ws2.add_chart(chart, "E2")

        wb.save(filepath)
        return filepath

    except ImportError as e:
        raise ImportError(f"openpyxl non disponible : {e}")


def generer_rapport_entrees_mensuel(mois, annee):
    """
    Génère un rapport PDF des entrées de carburant du mois,
    au format exact : en-tête bleu, lignes alternées, total jaune.
    """
    ensure_reports_dir()
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
            Image, HRFlowable
        )
        from reportlab.lib.units import cm

        nom_entreprise = get_parametre("nom_entreprise") or "Mon Entreprise"
        unite          = get_parametre("unite") or "L"
        operations     = get_all_operations(mois, annee)

        # Filtrer uniquement les entrées
        entrees = [op for op in operations if op["type"] == "entree"]
        entrees.sort(key=lambda x: x["date"])  # ordre chronologique

        mois_noms = ["", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
                     "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
        nom_mois = mois_noms[int(mois)]

        # Période : du premier au dernier jour avec entrée
        if entrees:
            date_debut = datetime.strptime(entrees[0]["date"],  "%Y-%m-%d").strftime("%d %B %Y")
            date_fin   = datetime.strptime(entrees[-1]["date"], "%Y-%m-%d").strftime("%d %B %Y")
            for en, fr in [
                ("January","Janvier"),("February","Février"),("March","Mars"),
                ("April","Avril"),("May","Mai"),("June","Juin"),
                ("July","Juillet"),("August","Août"),("September","Septembre"),
                ("October","Octobre"),("November","Novembre"),("December","Décembre"),
            ]:
                date_debut = date_debut.replace(en, fr)
                date_fin   = date_fin.replace(en, fr)
        else:
            date_debut = date_fin = f"1 {nom_mois} {annee}"

        total_entrees = sum(op["quantite"] for op in entrees)

        filename = f"rapport_entrees_{annee}_{int(mois):02d}.pdf"
        filepath = os.path.join(REPORTS_DIR, filename)

        # Couleurs
        BLEU_FONCE  = colors.HexColor("#1A3A6B")
        BLEU_CLAIR  = colors.HexColor("#BDD7EE")
        BLANC       = colors.white
        JAUNE       = colors.HexColor("#FFC000")
        NOIR        = colors.black
        ROUGE       = colors.HexColor("#8B0000")

        doc = SimpleDocTemplate(
            filepath, pagesize=A4,
            rightMargin=2.5*cm, leftMargin=2.5*cm,
            topMargin=2*cm, bottomMargin=2*cm
        )
        styles = getSampleStyleSheet()

        bold14 = ParagraphStyle("bold14",
            fontName="Helvetica-Bold", fontSize=14, leading=18,
            textColor=NOIR, spaceAfter=2, alignment=1)
        bold11 = ParagraphStyle("bold11",
            fontName="Helvetica-Bold", fontSize=11, leading=14,
            textColor=NOIR, spaceAfter=2, alignment=1)
        normal10 = ParagraphStyle("normal10",
            fontName="Helvetica", fontSize=10, leading=13,
            textColor=NOIR, spaceAfter=0)

        story = []

        # ── En-tête avec logo ─────────────────────────────────────
        LOGO_PATH = os.path.join(
            _get_base_dir(),
            "assets", "logo_entreprise.png"
        )

        if os.path.exists(LOGO_PATH):
            # Logo centré — largeur max 8cm, hauteur proportionnelle
            logo = Image(LOGO_PATH)
            ratio = logo.imageWidth / logo.imageHeight
            logo_w = 8 * cm
            logo_h = logo_w / ratio
            logo.drawWidth  = logo_w
            logo.drawHeight = logo_h
            logo.hAlign = "CENTER"
            story.append(logo)
            story.append(Spacer(1, 0.2*cm))
        else:
            # Fallback : nom entreprise en texte si pas de logo
            story.append(Paragraph(f"<b>{nom_entreprise.upper()}</b>", bold14))

        # Lignes rouges encadrant le titre (style logo M.G Sarlu)
        story.append(HRFlowable(width="100%", thickness=2.5,
                                color=ROUGE, spaceAfter=4))
        story.append(Paragraph(
            f"<b>RAPPORT DES ENTREES DE CARBURANT</b>", bold14))
        story.append(Paragraph(
            f"<b>PERIODE : Du {date_debut} au {date_fin}</b>", bold11))
        story.append(HRFlowable(width="100%", thickness=2.5,
                                color=ROUGE, spaceBefore=4))
        story.append(Spacer(1, 0.5*cm))
        story.append(Paragraph(
            f"Durant ce mois de {nom_mois} {annee}, les approvisionnements en carburant "
            f"enregistrés sont les suivants :", normal10))
        story.append(Spacer(1, 0.4*cm))

        # ── Tableau ───────────────────────────────────────────────
        col_date  = 7.5*cm
        col_qte   = 7.5*cm

        # Données
        table_data = [["DATE", f"ENTRÉE ({unite})"]]
        for op in entrees:
            # Reformater la date en DD/MM/YYYY
            try:
                d = datetime.strptime(op["date"], "%Y-%m-%d").strftime("%d/%m/%Y")
            except Exception:
                d = op["date"]
            qte_str = f"{op['quantite']:,.2f}".replace(",", " ").replace(".", ",")
            table_data.append([d, qte_str])

        # Ligne total
        total_str = f"{total_entrees:,.2f}".replace(",", " ").replace(".", ",")
        table_data.append(["TOTAL GENERAL", total_str])

        table = Table(table_data, colWidths=[col_date, col_qte])

        style = TableStyle([
            # ── En-tête ──
            ('BACKGROUND',   (0, 0), (-1, 0),  BLEU_FONCE),
            ('TEXTCOLOR',    (0, 0), (-1, 0),  BLANC),
            ('FONTNAME',     (0, 0), (-1, 0),  'Helvetica-Bold'),
            ('FONTSIZE',     (0, 0), (-1, 0),  11),
            ('ALIGN',        (0, 0), (-1, 0),  'CENTER'),
            ('TOPPADDING',   (0, 0), (-1, 0),  10),
            ('BOTTOMPADDING',(0, 0), (-1, 0),  10),

            # ── Lignes données — alternées ──
            ('FONTNAME',     (0, 1), (-1, -2), 'Helvetica'),
            ('FONTSIZE',     (0, 1), (-1, -2), 10),
            ('ALIGN',        (0, 1), (-1, -2), 'CENTER'),
            ('TOPPADDING',   (0, 1), (-1, -2), 7),
            ('BOTTOMPADDING',(0, 1), (-1, -2), 7),

            # ── Ligne total ──
            ('BACKGROUND',   (0, -1), (-1, -1), JAUNE),
            ('FONTNAME',     (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE',     (0, -1), (-1, -1), 11),
            ('ALIGN',        (0, -1), (-1, -1), 'CENTER'),
            ('TOPPADDING',   (0, -1), (-1, -1), 10),
            ('BOTTOMPADDING',(0, -1), (-1, -1), 10),

            # ── Grille ──
            ('GRID',         (0, 0), (-1, -1), 0.5, colors.HexColor("#AAAAAA")),
            ('BOX',          (0, 0), (-1, -1), 1,   BLEU_FONCE),
        ])

        # Lignes alternées blanc / bleu clair (impaires/paires)
        for i in range(1, len(table_data) - 1):  # hors en-tête et total
            bg = BLANC if i % 2 != 0 else BLEU_CLAIR
            style.add('BACKGROUND', (0, i), (-1, i), bg)

        table.setStyle(style)
        story.append(table)

        # ── Pied de page ─────────────────────────────────────────
        story.append(Spacer(1, 1*cm))
        story.append(Paragraph(
            f"Document généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')} "
            f"par GestionCarburantPro — {nom_entreprise}",
            ParagraphStyle("footer", fontName="Helvetica", fontSize=8,
                           textColor=colors.grey, alignment=1)
        ))

        doc.build(story)
        return filepath

    except ImportError as e:
        raise ImportError(f"ReportLab non disponible : {e}")



def generer_attestation(mois, annee, responsable=""):
    """Génère une attestation d'harmonisation mensuelle avec logo et 3 signatures."""
    ensure_reports_dir()
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, HRFlowable,
            Table, TableStyle, Image
        )
        from reportlab.lib.units import cm

        nom_entreprise = get_parametre("nom_entreprise") or "Mon Entreprise"
        unite          = get_parametre("unite") or "litres"
        entrees, sorties = get_totaux_mensuels(mois, annee)
        operations     = get_all_operations(mois, annee)
        stock_fin      = operations[0]["stock_apres"] if operations else 0

        mois_noms = ["", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
                     "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
        nom_mois = mois_noms[int(mois)]

        filename = f"attestation_{annee}_{int(mois):02d}.pdf"
        filepath = os.path.join(REPORTS_DIR, filename)

        BLEU        = colors.HexColor("#1A3A5C")
        BLEU_CLAIR  = colors.HexColor("#E8F1FB")
        BLEU_LIGNE  = colors.HexColor("#aabbcc")
        ROUGE       = colors.HexColor("#8B0000")
        BLANC       = colors.white

        doc = SimpleDocTemplate(filepath, pagesize=A4,
                                rightMargin=2.5*cm, leftMargin=2.5*cm,
                                topMargin=2*cm, bottomMargin=2*cm)

        styles = getSampleStyleSheet()
        center     = ParagraphStyle("AT_center", parent=styles["Normal"],
                                    alignment=1, spaceAfter=4)
        bold_title = ParagraphStyle("AT_bold_title", parent=center,
                                    fontName="Helvetica-Bold", fontSize=15,
                                    textColor=BLEU, spaceAfter=4)
        bold_sub   = ParagraphStyle("AT_bold_sub", parent=center,
                                    fontName="Helvetica-Bold", fontSize=12,
                                    textColor=BLEU, spaceAfter=4)
        normal_j   = ParagraphStyle("AT_normal", parent=styles["Normal"],
                                    fontSize=10, leading=14, spaceAfter=0,
                                    alignment=4)  # justifié

        story = []

        # ── Logo ─────────────────────────────────────────────────
        LOGO_PATH = os.path.join(
            _get_base_dir(),
            "assets", "logo_entreprise.png"
        )
        if os.path.exists(LOGO_PATH):
            logo = Image(LOGO_PATH)
            ratio = logo.imageWidth / logo.imageHeight
            logo_w = 7 * cm
            logo.drawWidth  = logo_w
            logo.drawHeight = logo_w / ratio
            logo.hAlign = "CENTER"
            story.append(logo)
            story.append(Spacer(1, 0.2*cm))
        else:
            story.append(Paragraph(nom_entreprise.upper(), bold_title))

        # ── Lignes rouges + titre ─────────────────────────────────
        story.append(HRFlowable(width="100%", thickness=2.5,
                                color=ROUGE, spaceAfter=6))
        story.append(Paragraph(
            "ATTESTATION D'HARMONISATION DU STOCK DE CARBURANT", bold_title))
        story.append(Paragraph(
            f"Période : {nom_mois} {annee}", bold_sub))
        story.append(HRFlowable(width="100%", thickness=2.5,
                                color=ROUGE, spaceBefore=4))
        story.append(Spacer(1, 0.7*cm))

        # ── Corps ─────────────────────────────────────────────────
        story.append(Paragraph(
            f"Le responsable soussigné atteste que le stock de carburant pour la "
            f"période du mois de <b>{nom_mois} {annee}</b> a été correctement géré "
            f"et que les données ci-dessous reflètent fidèlement les opérations "
            f"effectuées au cours de cette période.",
            normal_j
        ))
        story.append(Spacer(1, 0.7*cm))

        # ── Tableau données ───────────────────────────────────────
        data = [
            ["DÉSIGNATION",                  "VALEUR"],
            ["Période",                       f"{nom_mois} {annee}"],
            ["Total Entrées",                 f"{entrees:.2f} {unite}"],
            ["Total Sorties",                 f"{sorties:.2f} {unite}"],
            ["Bilan Net  (Entrées − Sorties)", f"{entrees - sorties:.2f} {unite}"],
            ["Stock en fin de période",        f"{stock_fin:.2f} {unite}"],
            ["Nombre d'opérations",            str(len(operations))],
            ["Date de génération",             datetime.now().strftime("%d/%m/%Y")],
        ]
        data_table = Table(data, colWidths=[10*cm, 6*cm])
        data_table.setStyle(TableStyle([
            # En-tête
            ("BACKGROUND",    (0, 0), (-1, 0), BLEU),
            ("TEXTCOLOR",     (0, 0), (-1, 0), BLANC),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, 0), 11),
            ("ALIGN",         (0, 0), (-1, 0), "CENTER"),
            # Corps
            ("FONTNAME",      (0, 1), (0, -1), "Helvetica-Bold"),
            ("BACKGROUND",    (0, 1), (0, -1), BLEU_CLAIR),
            ("ROWBACKGROUNDS",(1, 1), (-1, -1),
             [BLANC, colors.HexColor("#f5f9ff")]),
            ("ALIGN",         (1, 1), (-1, -1), "CENTER"),
            ("FONTSIZE",      (0, 1), (-1, -1), 10),
            # Grille
            ("GRID",          (0, 0), (-1, -1), 0.5, BLEU_LIGNE),
            ("BOX",           (0, 0), (-1, -1), 1,   BLEU),
            ("TOPPADDING",    (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(data_table)
        story.append(Spacer(1, 0.6*cm))

        story.append(Paragraph(
            "Je certifie l'exactitude des informations contenues dans ce document.",
            ParagraphStyle("AT_certif", parent=center, fontSize=10,
                           fontName="Helvetica-Oblique",
                           textColor=colors.HexColor("#444444"))
        ))
        story.append(Spacer(1, 1*cm))

        # ── Bloc 3 signatures ─────────────────────────────────────
        # Chaque bloc : titre bleu, zone vide pour signature, ligne nom + date
        col_w = (A4[0] - 5*cm) / 3   # largeur page utile / 3

        sig_data = [
            # Ligne titres
            ["POUR L'ENTREPRISE", "POUR LE FOURNISSEUR", "VISA DU DIRECTEUR"],
            # Espace signature
            ["", "", ""],
            # Nom
            ["Nom & Signature :", "Nom & Signature :", "Nom & Signature :"],
            # Date
            [datetime.now().strftime("%d / %m / %Y"),
             datetime.now().strftime("%d / %m / %Y"),
             datetime.now().strftime("%d / %m / %Y")],
        ]

        sig_table = Table(sig_data, colWidths=[col_w, col_w, col_w],
                          rowHeights=[0.7*cm, 2.5*cm, 0.6*cm, 0.6*cm])
        sig_table.setStyle(TableStyle([
            # Titres
            ("BACKGROUND",    (0, 0), (-1, 0), BLEU),
            ("TEXTCOLOR",     (0, 0), (-1, 0), BLANC),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, 0), 10),
            ("ALIGN",         (0, 0), (-1, 0), "CENTER"),
            ("VALIGN",        (0, 0), (-1, 0), "MIDDLE"),
            # Zone signature — fond blanc, hauteur généreuse
            ("BACKGROUND",    (0, 1), (-1, 1), BLANC),
            # Nom + Date
            ("FONTNAME",      (0, 2), (-1, -1), "Helvetica"),
            ("FONTSIZE",      (0, 2), (-1, -1), 9),
            ("ALIGN",         (0, 2), (-1, -1), "CENTER"),
            ("TEXTCOLOR",     (0, 2), (-1, -1), colors.HexColor("#333333")),
            # Grille globale
            ("BOX",           (0, 0), (-1, -1), 1,   BLEU),
            ("INNERGRID",     (0, 0), (-1, -1), 0.5, BLEU_LIGNE),
            ("TOPPADDING",    (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            # Ligne rouge sous les titres
            ("LINEBELOW",     (0, 0), (-1, 0), 2, ROUGE),
        ]))
        story.append(sig_table)

        # ── Pied de page ─────────────────────────────────────────
        story.append(Spacer(1, 0.8*cm))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
        story.append(Paragraph(
            f"Document généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')} "
            f"par GestionCarburantPro — {nom_entreprise}",
            ParagraphStyle("AT_footer", fontName="Helvetica", fontSize=8,
                           textColor=colors.grey, alignment=1)
        ))

        doc.build(story)
        return filepath

    except ImportError as e:
        raise ImportError(f"ReportLab non disponible : {e}")
