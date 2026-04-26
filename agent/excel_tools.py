import pandas as pd
import os
import json

def _read_excel_or_csv(file_path: str, nrows=None):
    """Yardımcı fonksiyon: Dosyayı okur."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Dosya bulunamadı: {file_path}")
        
    if file_path.lower().endswith('.csv'):
        return pd.read_csv(file_path, nrows=nrows)
    elif file_path.lower().endswith(('.xls', '.xlsx')):
        return pd.read_excel(file_path, nrows=nrows)
    else:
        raise ValueError("Desteklenmeyen dosya formatı. Lütfen .csv veya .xlsx kullanın.")

def get_excel_columns(file_path: str) -> str:
    """Excel veya CSV dosyasındaki sütun isimlerini (başlıkları) döndürür."""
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
            
        # Fallback (Kısmi eşleşme)
        partial_match = df.loc[df[lookup_column].str.lower().str.contains(lookup_value.lower(), na=False), target_column]
        if not partial_match.empty:
            matched_name = df.loc[partial_match.index[0], lookup_column]
            return f"Tam eşleşme yok, benzer kayıt ('{matched_name}'). Sonuç: {partial_match.iloc[0]}"
            
        return f"'{lookup_value}' bulunamadı."
    except Exception as e:
        return f"Hata: {str(e)}"

def excel_summary(file_path: str) -> str:
    """Dosyanın genel özetini (satır sayısı, sütun veri tipleri ve boş veri durumu) çıkarır."""
    try:
        df = _read_excel_or_csv(file_path)
        summary = []
        summary.append(f"Toplam Satır: {len(df)}")
        summary.append(f"Toplam Sütun: {len(df.columns)}")
        summary.append("Sütun Bilgileri:")
        for col in df.columns:
            dtype = df[col].dtype
            null_count = df[col].isnull().sum()
            summary.append(f" - {col}: Tip={dtype}, Boş Değer={null_count}")
        return "\n".join(summary)
    except Exception as e:
        return f"Hata: {str(e)}"

def excel_filter(file_path: str, filter_column: str, operator: str, filter_value: str) -> str:
    """
    Belirli bir sütuna göre verileri filtreler.
    Operatörler: '==', '>', '<', '>=', '<=', 'contains'
    İlk 5 eşleşmeyi JSON formatında döndürür.
    """
    try:
        df = _read_excel_or_csv(file_path)
        
        if filter_column not in df.columns:
            return f"Hata: Sütun bulunamadı. Mevcut sütunlar: {', '.join(df.columns)}"
            
        # Filtreleme mantığı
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
            
        # Sonucu döndür (Ajan token sınırını aşmamak için ilk 5 kaydı gösteriyoruz)
        result_count = len(filtered_df)
        head_json = filtered_df.head(5).to_json(orient='records', force_ascii=False)
        return f"Toplam {result_count} eşleşme bulundu. İlk 5 kayıt: {head_json}"
    except Exception as e:
        return f"Hata: {str(e)}"

def excel_aggregate(file_path: str, group_by_column: str, aggregate_column: str, agg_function: str = 'sum') -> str:
    """
    Verileri gruplayıp toplama (sum), ortalama (mean), veya sayma (count) işlemi yapar.
    Örn: 'Departman'a göre 'Maaş'ları topla.
    """
    try:
        df = _read_excel_or_csv(file_path)
        
        if group_by_column not in df.columns or aggregate_column not in df.columns:
            return "Hata: Belirtilen gruplama veya toplama sütunu bulunamadı."
            
        # Sayısal veri olması gerektiği için dönüşüm yapalım (count hariç)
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
            
        # En yüksek 5 değeri gösterelim (özet için)
        result_df = result_df.sort_values(by=aggregate_column, ascending=False).head(5)
        return f"Gruplama Sonucu ({agg_function}) - İlk 5:\n{result_df.to_json(orient='records', force_ascii=False)}"
    except Exception as e:
        return f"Hata: {str(e)}"

# Ajan Tool Schemaları (Kısaltılmış liste)
EXCEL_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_excel_columns",
            "description": "Dosyanın başlıklarını getirir.",
            "parameters": {"type": "object", "properties": {"file_path": {"type": "string"}}, "required": ["file_path"]}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "excel_vlookup",
            "description": "Düşeyara yapar.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "lookup_value": {"type": "string"},
                    "lookup_column": {"type": "string"},
                    "target_column": {"type": "string"}
                },
                "required": ["file_path", "lookup_value", "lookup_column", "target_column"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "excel_summary",
            "description": "Dosyadaki satır/sütun sayısını ve boş veri analizini özetler.",
            "parameters": {"type": "object", "properties": {"file_path": {"type": "string"}}, "required": ["file_path"]}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "excel_filter",
            "description": "Veriyi operatörlerle (>, <, ==, contains) filtreler.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "filter_column": {"type": "string"},
                    "operator": {"type": "string", "enum": ["==", ">", "<", ">=", "<=", "contains"]},
                    "filter_value": {"type": "string"}
                },
                "required": ["file_path", "filter_column", "operator", "filter_value"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "excel_aggregate",
            "description": "Veriyi gruplar ve özetler (sum, mean, count).",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "group_by_column": {"type": "string"},
                    "aggregate_column": {"type": "string"},
                    "agg_function": {"type": "string", "enum": ["sum", "mean", "count"]}
                },
                "required": ["file_path", "group_by_column", "aggregate_column", "agg_function"]
            }
        }
    }
]
