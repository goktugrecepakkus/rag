# Antigravity AI Assistant Context

## Proje Hakkında (About the Project)
Bu proje, Dokuz Eylül Üniversitesi FinTech dersi kapsamında geliştirilen bir "Akıllı Windows Otomasyon Ajanı"dır.
Projenin temel amacı, yerel bir LLM (Ollama) kullanarak doğal dildeki komutları yorumlamak ve Windows sistem görevlerini (süreç yönetimi, dosya işlemleri vb.) bir ReAct (Reasoning and Acting) döngüsü üzerinden yürütmektir.

## Teknoloji Yığını (Tech Stack)
- **Dil:** Python 3.10+
- **Yapay Zeka:** Ollama (Yerel LLM - Llama 3.2 vb.)
- **Platform:** Windows 10/11
- **Mimari:** ReAct Loop (Düşünme ve Eylem Döngüsü)

## Geliştirme Aşamaları
Proje 3 haftalık bir süreçte geliştirilmektedir:
1. **Hafta 1:** Temel altyapının kurulması (Ollama entegrasyonu, basit sistem komutları).
2. **Hafta 2:** Araç kullanımı (Tool calling) ve ReAct döngüsünün güçlendirilmesi.
3. **Hafta 3 (Mevcut Aşama):** FinTech güvenlik paketinin entegrasyonu.
   - İşlem CSV'lerini analiz eden dolandırıcılık tespit aracı (Fraud detection).
   - Rol tabanlı erişim kontrolü (RBAC).
   - Hassas işlemler için PIN tabanlı kimlik doğrulama.
   - Finansal raporlar için dosya şifreleme.
   - Tüm eylemler için denetim günlüğü (Audit logging).
   - Sistem komutu yürütmesini güvenli bir beyaz listeyle (whitelist) sınırlandırma.

## Antigravity (Yapay Zeka Asistanı) İçin Notlar
- Projenin ana dosyası `ollama_agent.py`'dir.
- Geliştirmeler sırasında **güvenlik (security)** ve **doğru araç yönlendirmesi (tool pathing)** çok önemlidir.
- FinTech bağlamı unutulmamalıdır; finansal verilerin işlendiği senaryolara uygun korumalar (RBAC, PIN, şifreleme) kodlanmıştır.
- Herhangi bir yeni özellik eklenirken mevcut güvenlik kısıtlamalarına (whitelist, RBAC) uygun hareket edilmelidir.

Bu dosya, Antigravity asistanının projeye hızlıca adapte olması ve doğru bağlamda kod üretmesi için oluşturulmuştur.
