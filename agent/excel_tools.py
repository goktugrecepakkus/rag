"""
Comprehensive Excel automation tools for the Windows AI Agent.
Uses openpyxl for file manipulation and pandas for data analysis.
"""
import pandas as pd
import os
import json
import subprocess
import logging

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

# Default save location: Desktop
DESKTOP_PATH = os.path.join(os.path.expanduser("~"), "Desktop")


def _resolve_path(file_path: str) -> str:
    """If only a filename is given, prepend Desktop path."""
    if not os.path.dirname(file_path):
        return os.path.join(DESKTOP_PATH, file_path)
    return file_path


def _ensure_xlsx(file_path: str) -> str:
    """Ensure the file has .xlsx extension."""
    if not file_path.lower().endswith('.xlsx'):
        file_path += '.xlsx'
    return file_path


# ─── Pandas-Based Analysis Tools (preserved) ─────────────────────

def _read_excel_or_csv(file_path: str, nrows=None):
    """Yardımcı fonksiyon: Dosyayı okur."""
    file_path = _resolve_path(file_path)
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Dosya bulunamadı: {file_path}")
    if file_path.lower().endswith('.csv'):
        return pd.read_csv(file_path, nrows=nrows)
    elif file_path.lower().endswith(('.xls', '.xlsx')):
        return pd.read_excel(file_path, nrows=nrows)
    else:
        raise ValueError("Desteklenmeyen dosya formatı. Lütfen .csv veya .xlsx kullanın.")


def get_excel_columns(file_path: str) -> str:
    """Excel veya CSV dosyasındaki sütun isimlerini döndürür."""
    try:
        df = _read_excel_or_csv(file_path, nrows=0)
        return f"Dosyadaki Sütunlar: {', '.join(df.columns.tolist())}"
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_vlookup(file_path: str, lookup_value: str, lookup_column: str, target_column: str) -> str:
    """Belirtilen sütunda değeri arar ve hedef sütundaki karşılığını döndürür."""
    try:
        df = _read_excel_or_csv(file_path)
        if lookup_column not in df.columns or target_column not in df.columns:
            return f"Hata: Sütun bulunamadı. Mevcut sütunlar: {', '.join(df.columns)}"
        df[lookup_column] = df[lookup_column].astype(str)
        lookup_value = str(lookup_value)
        match = df.loc[df[lookup_column].str.lower() == lookup_value.lower(), target_column]
        if not match.empty:
            return f"Bulunan Sonuç: {match.iloc[0]}"
        partial = df.loc[df[lookup_column].str.lower().str.contains(lookup_value.lower(), na=False), target_column]
        if not partial.empty:
            matched_name = df.loc[partial.index[0], lookup_column]
            return f"Tam eşleşme yok, benzer kayıt ('{matched_name}'). Sonuç: {partial.iloc[0]}"
        return f"'{lookup_value}' bulunamadı."
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_summary(file_path: str) -> str:
    """Dosyanın genel özetini çıkarır."""
    try:
        df = _read_excel_or_csv(file_path)
        summary = [f"Toplam Satır: {len(df)}", f"Toplam Sütun: {len(df.columns)}", "Sütun Bilgileri:"]
        for col in df.columns:
            null_count = df[col].isnull().sum()
            summary.append(f" - {col}: Tip={df[col].dtype}, Boş Değer={null_count}")
        return "\n".join(summary)
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_filter(file_path: str, filter_column: str, operator: str, filter_value: str) -> str:
    """Belirli bir sütuna göre verileri filtreler."""
    try:
        df = _read_excel_or_csv(file_path)
        if filter_column not in df.columns:
            return f"Hata: Sütun bulunamadı. Mevcut sütunlar: {', '.join(df.columns)}"
        if operator == '==':
            filtered_df = df[df[filter_column].astype(str).str.lower() == str(filter_value).lower()]
        elif operator == '>':
            filtered_df = df[pd.to_numeric(df[filter_column], errors='coerce') > float(filter_value)]
        elif operator == '<':
            filtered_df = df[pd.to_numeric(df[filter_column], errors='coerce') < float(filter_value)]
        elif operator == '>=':
            filtered_df = df[pd.to_numeric(df[filter_column], errors='coerce') >= float(filter_value)]
        elif operator == '<=':
            filtered_df = df[pd.to_numeric(df[filter_column], errors='coerce') <= float(filter_value)]
        elif operator == 'contains':
            filtered_df = df[df[filter_column].astype(str).str.lower().str.contains(str(filter_value).lower(), na=False)]
        else:
            return f"Hata: Geçersiz operatör '{operator}'."
        if filtered_df.empty:
            return "Filtreyle eşleşen veri bulunamadı."
        result_count = len(filtered_df)
        head_json = filtered_df.head(5).to_json(orient='records', force_ascii=False)
        return f"Toplam {result_count} eşleşme bulundu. İlk 5 kayıt: {head_json}"
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_aggregate(file_path: str, group_by_column: str, aggregate_column: str, agg_function: str = 'sum') -> str:
    """Verileri gruplayıp toplama, ortalama veya sayma işlemi yapar."""
    try:
        df = _read_excel_or_csv(file_path)
        if group_by_column not in df.columns or aggregate_column not in df.columns:
            return "Hata: Belirtilen gruplama veya toplama sütunu bulunamadı."
        if agg_function in ['sum', 'mean']:
            df[aggregate_column] = pd.to_numeric(df[aggregate_column], errors='coerce')
        grouped = df.groupby(group_by_column)[aggregate_column]
        if agg_function == 'sum':
            result_df = grouped.sum().reset_index()
        elif agg_function == 'mean':
            result_df = grouped.mean().reset_index()
        elif agg_function == 'count':
            result_df = grouped.count().reset_index()
        else:
            return "Hata: Geçersiz aggregation fonksiyonu (sum, mean, count desteklenir)."
        result_df = result_df.sort_values(by=aggregate_column, ascending=False).head(5)
        return f"Gruplama Sonucu ({agg_function}) - İlk 5:\n{result_df.to_json(orient='records', force_ascii=False)}"
    except Exception as e:
        return f"Hata: {str(e)}"


# ─── openpyxl-Based Workbook Tools (NEW) ─────────────────────────

def excel_create_workbook(file_path: str, sheet_name: str = "Sayfa1") -> str:
    """Yeni boş .xlsx dosyası oluşturur ve masaüstüne kaydeder."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name
        wb.save(file_path)
        return f"Excel dosyası oluşturuldu: {file_path}"
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_write_cell(file_path: str, sheet: str, cell: str, value: str) -> str:
    """Belirli bir hücreye değer yazar."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path)
        if sheet not in wb.sheetnames:
            return f"Hata: '{sheet}' sayfası bulunamadı. Mevcut: {', '.join(wb.sheetnames)}"
        ws = wb[sheet]
        # Try numeric conversion
        try:
            value = float(value)
            if value == int(value):
                value = int(value)
        except (ValueError, TypeError):
            pass
        ws[cell] = value
        wb.save(file_path)
        return f"'{cell}' hücresine '{value}' yazıldı."
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_write_range(file_path: str, sheet: str, start_cell: str, data: str) -> str:
    """Bir aralığa 2D veri yazar. data: JSON array of arrays, örn: '[["Ad","Yaş"],["Ali",25]]'"""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        rows = json.loads(data) if isinstance(data, str) else data
        wb = load_workbook(file_path)
        if sheet not in wb.sheetnames:
            return f"Hata: '{sheet}' sayfası bulunamadı."
        ws = wb[sheet]
        from openpyxl.utils.cell import coordinate_from_string, column_index_from_string
        col_letter, start_row = coordinate_from_string(start_cell.upper())
        start_col = column_index_from_string(col_letter)
        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                try:
                    val = float(val)
                    if val == int(val):
                        val = int(val)
                except (ValueError, TypeError):
                    pass
                ws.cell(row=start_row + r_idx, column=start_col + c_idx, value=val)
        wb.save(file_path)
        return f"{len(rows)} satır veri '{start_cell}' hücresinden itibaren yazıldı."
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_read_cell(file_path: str, sheet: str, cell: str) -> str:
    """Belirli bir hücredeki değeri okur."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path, data_only=True)
        if sheet not in wb.sheetnames:
            return f"Hata: '{sheet}' sayfası bulunamadı."
        ws = wb[sheet]
        value = ws[cell].value
        return f"Hücre {cell} = {value}"
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_read_range(file_path: str, sheet: str, start_cell: str, end_cell: str) -> str:
    """Belirli aralıktaki verileri JSON olarak okur."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path, data_only=True)
        if sheet not in wb.sheetnames:
            return f"Hata: '{sheet}' sayfası bulunamadı."
        ws = wb[sheet]
        data = []
        for row in ws[start_cell:end_cell]:
            data.append([cell.value for cell in row])
        return json.dumps(data, ensure_ascii=False, default=str)
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_add_sheet(file_path: str, sheet_name: str) -> str:
    """Mevcut dosyaya yeni sayfa ekler."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path)
        if sheet_name in wb.sheetnames:
            return f"Hata: '{sheet_name}' sayfası zaten mevcut."
        wb.create_sheet(title=sheet_name)
        wb.save(file_path)
        return f"'{sheet_name}' sayfası eklendi."
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_list_sheets(file_path: str) -> str:
    """Dosyadaki sayfa isimlerini listeler."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path)
        return f"Sayfalar: {', '.join(wb.sheetnames)}"
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_delete_sheet(file_path: str, sheet_name: str) -> str:
    """Sayfayı siler."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path)
        if sheet_name not in wb.sheetnames:
            return f"Hata: '{sheet_name}' sayfası bulunamadı."
        if len(wb.sheetnames) == 1:
            return "Hata: Son sayfa silinemez."
        del wb[sheet_name]
        wb.save(file_path)
        return f"'{sheet_name}' sayfası silindi."
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_format_cell(file_path: str, sheet: str, cell: str,
                      bold: str = "false", font_color: str = "",
                      bg_color: str = "", font_size: str = "") -> str:
    """Hücre formatlama: bold, renk, font boyutu."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path)
        if sheet not in wb.sheetnames:
            return f"Hata: '{sheet}' sayfası bulunamadı."
        ws = wb[sheet]
        c = ws[cell]
        is_bold = bold.lower() in ('true', '1', 'yes', 'evet')
        font_kwargs = {'bold': is_bold}
        if font_color:
            font_kwargs['color'] = font_color.replace('#', '')
        if font_size:
            font_kwargs['size'] = int(font_size)
        c.font = Font(**font_kwargs)
        if bg_color:
            c.fill = PatternFill(start_color=bg_color.replace('#', ''),
                                 end_color=bg_color.replace('#', ''),
                                 fill_type='solid')
        wb.save(file_path)
        return f"'{cell}' hücresi formatlandı."
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_set_formula(file_path: str, sheet: str, cell: str, formula: str) -> str:
    """Hücreye Excel formülü yazar (örn: =SUM(A1:A10))."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path)
        if sheet not in wb.sheetnames:
            return f"Hata: '{sheet}' sayfası bulunamadı."
        ws = wb[sheet]
        if not formula.startswith('='):
            formula = '=' + formula
        ws[cell] = formula
        wb.save(file_path)
        return f"'{cell}' hücresine formül yazıldı: {formula}"
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_auto_width(file_path: str, sheet: str) -> str:
    """Sütun genişliklerini içeriğe göre otomatik ayarlar."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path)
        if sheet not in wb.sheetnames:
            return f"Hata: '{sheet}' sayfası bulunamadı."
        ws = wb[sheet]
        for col in ws.columns:
            max_length = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[col_letter].width = min(max_length + 3, 50)
        wb.save(file_path)
        return f"'{sheet}' sayfasındaki sütun genişlikleri ayarlandı."
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_create_chart(file_path: str, sheet: str, chart_type: str,
                       data_range: str, title: str = "Grafik") -> str:
    """Veriden grafik oluşturur. chart_type: bar, line, pie. data_range: 'A1:B5' formatında."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path)
        if sheet not in wb.sheetnames:
            return f"Hata: '{sheet}' sayfası bulunamadı."
        ws = wb[sheet]

        chart_map = {'bar': BarChart, 'line': LineChart, 'pie': PieChart}
        chart_type_lower = chart_type.lower()
        if chart_type_lower not in chart_map:
            return f"Hata: Desteklenen grafik türleri: bar, line, pie"

        chart = chart_map[chart_type_lower]()
        chart.title = title
        chart.style = 10

        # Parse range like "A1:B5"
        parts = data_range.upper().split(':')
        from openpyxl.utils.cell import coordinate_from_string, column_index_from_string
        start_col_letter, start_row = coordinate_from_string(parts[0])
        end_col_letter, end_row = coordinate_from_string(parts[1])
        start_col = column_index_from_string(start_col_letter)
        end_col = column_index_from_string(end_col_letter)

        cats = Reference(ws, min_col=start_col, min_row=start_row + 1, max_row=end_row)
        for col_idx in range(start_col + 1, end_col + 1):
            values = Reference(ws, min_col=col_idx, min_row=start_row, max_row=end_row)
            chart.add_data(values, titles_from_data=True)
        chart.set_categories(cats)

        # Place chart below the data
        chart_cell = f"A{end_row + 2}"
        ws.add_chart(chart, chart_cell)
        wb.save(file_path)
        return f"'{chart_type}' grafik oluşturuldu ve '{chart_cell}' konumuna eklendi."
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_add_table(file_path: str, sheet: str, start_cell: str,
                    end_cell: str, table_name: str = "Tablo1") -> str:
    """Veri aralığına Excel tablo stili uygular."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        wb = load_workbook(file_path)
        if sheet not in wb.sheetnames:
            return f"Hata: '{sheet}' sayfası bulunamadı."
        ws = wb[sheet]
        ref = f"{start_cell}:{end_cell}"
        tab = Table(displayName=table_name, ref=ref)
        style = TableStyleInfo(name="TableStyleMedium9", showFirstColumn=False,
                               showLastColumn=False, showRowStripes=True, showColumnStripes=False)
        tab.tableStyleInfo = style
        ws.add_table(tab)
        wb.save(file_path)
        return f"'{ref}' aralığına '{table_name}' tablosu eklendi."
    except Exception as e:
        return f"Hata: {str(e)}"


def excel_open_file(file_path: str) -> str:
    """Oluşturulan .xlsx dosyasını Excel'de açar."""
    try:
        file_path = _ensure_xlsx(_resolve_path(file_path))
        if not os.path.exists(file_path):
            return f"Hata: '{file_path}' dosyası bulunamadı."
        os.startfile(file_path)
        return f"'{file_path}' Excel'de açıldı."
    except Exception as e:
        return f"Hata: {str(e)}"
