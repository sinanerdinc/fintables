
<p align="center">
  <img src="https://raw.githubusercontent.com/sinanerdinc/fintables/main/icon.png" width="128" height="128" alt="Fintables icon">
</p>


<h1 align="center">Fintables</h1>

<p align="center">
  Unofficial Python SDK, CLI & MCP Server.
</p>



## Özellikler
- **Giriş gerektirmeyenler**: Şirket detayları (`company`), sembol özeti (`symbol summary`), arama (`search`), fonlar (`fund`), videolar (`video`).
- **Giriş gerektirenler**: Finansal tablolar (`symbol sheets`), haber akışı (`feed`), ajanda, bültenler, yazılar, favoriler, notlar, sanal portföy, bildirimler.
- **Üyelik gerektirenler**: Analist değerlendirmeleri (`analyst`) Fintables **Pro/Evo** üyeliği ister; aksi halde açık bir hata mesajı döner.
- **MCP sunucusu**: Claude, Cursor vb. için varsayılan olarak salt-okunur, LLM'e göre sadeleştirilmiş çıktılar.
- **Zengin terminal görünümü** (`rich`) ve otomasyon için dilden bağımsız `--output json`.
- **Dayanıklı istemci**: Oturum (token) saklama, otomatik yeniden deneme, kısa süreli önbellek.

## Kurulum
### Yazılımcı değilseniz: AI asistanınıza kurdurun
Terminal komutu çalıştırabilen bir AI asistanına (Claude Code, Cursor, Codex vb.) şu mesajı yapıştırın:

```text
https://raw.githubusercontent.com/sinanerdinc/fintables/main/AGENTS.md adresindeki talimatları oku ve
fintables'ı bilgisayarıma kur. Güvenlik kurallarına harfiyen uy.
```

Asistan kurulumu yapar ve programı Claude Desktop, Cursor gibi uygulamanıza bağlar. Şifrenizi asistana
**yazmazsınız**: giriş adımında, kendi terminal pencerenizde açtığınız komuta siz girersiniz. Ayrıntılar:
[AGENTS.md](AGENTS.md).

### pip ile
```bash
pip install fintables
```

## Yapılandırma

### 1. Önerilen: `fintables auth login`
```bash
fintables auth login      # e-posta ve şifreyi sorar
fintables auth status     # saklanan oturum + API'ye gönderilen mobil istemci kimliği
fintables auth logout     # saklanan oturumu siler
```
Şifreniz **kaydedilmez**; yalnızca access/refresh token'ları `~/.config/fintables/session.json`
dosyasına (izin `0600`) yazılır. Sonraki komutlar ve MCP sunucusu her çağrıda yeniden giriş yapmak
yerine bu oturumu kullanır, süresi dolunca token otomatik yenilenir.

### 2. Ortam değişkenleri / `.env`
Otomasyon veya CI için kimlik bilgilerini ortam değişkeni olarak verebilirsiniz
(`FINTABLES_USERNAME` eski ad olarak hâlâ desteklenir):

```bash
export FINTABLES_EMAIL='kullanici@ornek.com'
export FINTABLES_PASSWORD='parola#123'
```

```powershell
$env:FINTABLES_EMAIL = 'kullanici@ornek.com'
$env:FINTABLES_PASSWORD = 'parola#123'
```

`.env` dosyası şu sırayla okunur (sonraki öncekini ezer): `~/.config/fintables/.env`, çalışılan dizindeki `.env`.
Tüm ayarlar için [.env.example](.env.example) dosyasına bakın.

### Mobil istemci sürümü (force update)
API'ye giden isteklerde `User-Agent: fintables-mobile/<build> (<version>)` gönderilir. Bu değerler tek bir
yerden, paketle birlikte gelen [src/fintables/mobile_client.json](src/fintables/mobile_client.json) dosyasından okunur:

```json
{ "build_number": "337", "build_version": "2.29.7", "impersonate": "chrome131_android" }
```

Fintables uygulama güncellemesini zorunlu kılarsa:
- **Yeni sürüm yayınlamak için:** GitHub → Actions → **"Bump mobile client & release"** → build ve version'ı girin.
  Workflow JSON'u günceller, testleri koşar, `main`'e commit atar, bir sonraki patch tag'ini (ör. `v0.1.6`) oluşturur,
  GitHub release açar ve PyPI'a yayınlar. Yerelde aynı işi `python scripts/bump_mobile_client.py --build 338 --version 2.30.0` yapar.
- **Yeni sürümü beklemeden geçici çözüm:** `FINTABLES_MOBILE_BUILD` / `FINTABLES_MOBILE_VERSION` ortam değişkenleri JSON'u ezer.

## Model Context Protocol (MCP) Yapay Zeka Entegrasyonu

`fintables`, Claude Desktop, Antigravity IDE, Cursor veya vLLM/Ollama destekli yapay zeka ajanlarıyla doğrudan konuşturulabilir.

### MCP Sunucusunu Başlatma:
```bash
# Standart STDIO modunda çalıştırma (Claude Desktop / IDE'ler için)
fintables mcp

# veya HTTP / SSE modunda
fintables mcp --transport http
fintables mcp --transport sse
```

### Claude Desktop / Cursor Konfigürasyonu (`claude_desktop_config.json`):
[uv](https://docs.astral.sh/uv/) kuruluysa paketi ayrıca kurmanıza ya da sanal ortam yolu vermenize gerek yoktur:

```json
{
  "mcpServers": {
    "fintables": {
      "command": "uvx",
      "args": ["fintables", "mcp"]
    }
  }
}
```

Önce terminalde bir kez `fintables auth login` (veya `uvx fintables auth login`) çalıştırmanız yeterlidir.
Alternatif olarak `"env": {"FINTABLES_EMAIL": "...", "FINTABLES_PASSWORD": "..."}` verebilirsiniz.
`pip` ile kurduysanız `"command": "fintables"` kullanın (sanal ortamdaysanız tam yolu verin, ör. `.venv/bin/fintables`).

### Docker ile çalıştırma
Her release `ghcr.io/sinanerdinc/fintables` olarak (amd64/arm64) yayınlanır. Varsayılan komut MCP sunucusunu
HTTP modunda `8000` portunda başlatır:

```bash
docker run -d --name fintables \
  -e FINTABLES_EMAIL=... -e FINTABLES_PASSWORD=... \
  -v fintables-data:/data \
  -p 127.0.0.1:8000:8000 \
  ghcr.io/sinanerdinc/fintables:latest
# MCP adresi: http://127.0.0.1:8000/mcp
```

HTTP modunda kimlik doğrulama yoktur; sunucuya erişebilen herkes hesabınızla sorgu yapabilir. Bu yüzden portu
yukarıdaki gibi yalnızca `127.0.0.1`'e açın. Oturum bilgileri (`session.json`) `/data` volume'unda saklanır.

STDIO modunda (Claude Desktop vb.) ya da CLI olarak da kullanılabilir:

```json
"command": "docker",
"args": ["run", "-i", "--rm", "--env-file", "/tam/yol/.env", "ghcr.io/sinanerdinc/fintables", "mcp"]
```

```bash
docker run --rm --env-file .env ghcr.io/sinanerdinc/fintables search THYAO
```

### Salt-okunur varsayılan
MCP sunucusu varsayılan olarak **yalnızca okuma** araçlarını açar. Not ekleme/silme, portföy oluşturma/silme,
alım-satım kaydı, favori ve bildirim işlemleri için açıkça izin verin:

```json
"args": ["fintables", "mcp", "--allow-write"]
```

Yazma araçları MCP `readOnlyHint` / `destructiveHint` işaretleri taşır; böylece istemciler silme gibi işlemlerden
önce onay isteyebilir. Portföy araçları UUID yerine portföy adını da kabul eder.

Artık Claude veya AI Ajanınıza şöyle sorular sorabilirsiniz;
- FROTO (Ford Otosan) için Fintables'taki son KAP açıklamalarını, haber akışını ve yayınlanmış araştırma raporlarını getir. Şirketle ilgili son dönemdeki en kritik gelişme nedir?
- ADE ve GPZ kodlu yatırım fonlarının son dönem getirilerini, risk skorlarını ve portföylerindeki varlık dağılımlarını karşılaştır.
- TTRAK için hedef fiyat analist tahminleri nedir?

## CLI Kullanımı
```bash
# Şirket bilgisi
fintables company ASELS

# Sembol özeti
fintables symbol ASELS summary

# Analist tahminleri (Pro/Evo üyelik gerekir)
fintables analyst ASELS
fintables analyst ASELS --model-portfolio

# Çoklu arama
fintables search Polyester

# Finansal tablolar (Authenticated)
fintables symbol FROTO sheets
fintables symbol FROTO sheets --sheet balance --periods 5

# Haber akışı (Authenticated)
fintables feed
fintables feed FROTO

# Favori hisseler (Authenticated)
fintables watchlist add FROTO
fintables watchlist remove FROTO

# Notlar (Authenticated)
fintables memo list
fintables memo add FROTO "Beklentim pozitif"
fintables memo update 42212 "Güncellenmiş not"
fintables memo delete 42212

# Fonlar
fintables fund TLY
fintables fund MAC

# Araştırma Yazıları & Şirket Notları (Authenticated)
fintables post list                                          # tüm yazıları listele
fintables post list --filter "Şirket Notları"               # kategori filtresi
fintables post list --page 2                                 # sayfa ilerle
fintables post read altny-analist-toplantisi-notlari-2026-6 # yazıyı oku (+ benzer yazılar)
fintables post read <slug> --output json                    # JSON çıktı

# Bültenler (Authenticated)
fintables newsletter list                                    # tüm bültenleri listele
fintables newsletter list --category bist                   # kategori filtresi
fintables newsletter list --filter "Günlük"                 # başlık/kategori filtresi
fintables newsletter list --page 2                          # sayfa ilerle
fintables newsletter read endekslerde-tarihi-degisim        # bülten içeriğini oku
fintables newsletter read <slug> --output json              # JSON çıktı

# Videolar (YouTube & Borsa Programları)
fintables video list                                         # videoları listele
fintables video list --series "Haftalık Sohbetler"           # seriye göre filtrele
fintables video list --series "Halka Arz Oluyor"             # halka arz videoları
fintables video list --filter "Bilanço"                      # başlığa göre filtrele
fintables video list --page 2                                # sayfa ilerle
fintables video show bilanco-donemini-kapatiyoruz-fintables-haftalik-sohbetler-149 # detay & bölümler
fintables video show <slug> --output json                    # JSON formatında çıktı

# Ajanda / Ekonomik Takvim (Authenticated)
fintables agenda                         # bugünün ajandası (varsayılan)
fintables agenda today                   # bugün
fintables agenda thisWeek                # bu hafta
fintables agenda nextWeek                # gelecek hafta
fintables agenda thisWeek --type dividend  # sadece temettüler
fintables agenda thisWeek --type macro     # sadece makro veriler
fintables agenda thisWeek --output json    # JSON çıktı

# Sanal Portföy (Authenticated)
fintables portfolio list                                                # tüm portföyleri listele
fintables portfolio create "Benim Portföyüm"                           # yeni portföy oluştur
fintables portfolio show "Benim Portföyüm"                             # pozisyonları göster
fintables portfolio buy  "Benim Portföyüm" SASA 250000 2.76 --date 2026-09-22   # alış ekle
fintables portfolio sell "Benim Portföyüm" SASA 100000 3.10 --date 2026-09-22   # satış ekle
fintables portfolio delete "Benim Portföyüm"                           # portföyü sil (onay ister, -y ile atlanır)
fintables portfolio rename "Benim Portföyüm" "Yeni İsim"               # portföy adını değiştir

# UUID ile de kullanılabilir (isimsiz veya belirsiz durumlarda)
fintables portfolio show ad857c49-d902-4f58-a57a-6429e7b40460

# Bildirimler (Authenticated)
fintables notification list                   # bildirimleri listele
fintables notification list --page-size 50    # sayfa boyutu ile listele
fintables notification unread                 # okunmamış bildirim durumu ve son okuma tarihi
fintables notification mark-read              # tüm bildirimleri okundu olarak işaretle
fintables notification list --output json     # JSON çıktısı

# Dil Desteği (i18n)
fintables --lang tr [KOMUT]                   # Türkçe CLI ve çıktılar (varsayılan: sistem dili veya tr)
fintables --lang en [COMMAND]                 # İngilizce CLI ve çıktılar
# Veya ortam değişkeni:
export FINTABLES_LANG=tr  # ya da en
# Not: --output json her zaman API'nin ham verisidir, dil seçiminden etkilenmez.
```


## Shell Otomatik Tamamlama (Autocompletion)

Terminalde `fintables` komutlarını ve hisse kodlarını `<TAB>` tuşu ile otomatik tamamlamak için kullandığınız kabuğa uygun komutla bir defalık kurulum yapabilirsiniz:

```bash
# Zsh kullanıyorsanız (Mac varsayılanı)
fintables --install-completion zsh

# Bash kullanıyorsanız
fintables --install-completion bash

# Fish kullanıyorsanız
fintables --install-completion fish
```
*(Kurulum tamamlandıktan sonra terminalinizi kapatıp açmanız veya `source ~/.zshrc` çalıştırmanız yeterlidir.)*

## İnteraktif Shell / REPL Modu

Her komut için tekrar `fintables` yazmak yerine interaktif bir finans terminali ortamı başlatabilirsiniz:

```bash
fintables shell
```

```text
🚀 Fintables Interactive Shell (v0.1.0)
fintables> company ASELS
fintables> symbol FROTO summary
fintables> watchlist add FROTO
fintables> exit
```

## Python SDK Kullanımı

Paketi başka bir Python projesinde kütüphane/SDK olarak kullanmak isterseniz `FintablesClient` istemcisini ve endpoint fonksiyonlarını doğrudan import edebilirsiniz:

```python
import asyncio
from fintables import FintablesClient
from fintables.api.endpoints import get_company, get_symbol_summary, add_favorite

async def main():
    async with FintablesClient() as client:
        # Şirket detayları (Public)
        company = await get_company(client, "ASELS")
        print(f"Şirket Kodu: {company.code} | Ünvan: {company.title}")

        # Sembol özeti (Public)
        summary = await get_symbol_summary(client, "ASELS")
        print(f"Sektör Sayısı: {len(summary.data.sectors)}")

        # Favori ekleme (giriş gerekir: `fintables auth login` oturumu veya FINTABLES_EMAIL/PASSWORD)
        # res = await add_favorite(client, "ASELS")

if __name__ == "__main__":
    asyncio.run(main())
```

Hatalar `fintables.exceptions` altındadır: `AuthError`, `EntitlementError` (üyelik kapsamı dışında, HTTP 403),
`NotFoundError`, `RateLimitError`, `NetworkError`, `BlockedError` (Cloudflare), `ClientOutdatedError` (force update).

## Geliştirme

```bash
uv sync --all-extras
uv run pytest              # birim testleri (canlı API'ye gitmez)
uv run pytest -m e2e       # canlı testler: FINTABLES_EMAIL/PASSWORD gerekir
```

- **CI** (`.github/workflows/ci.yml`): her push/PR'da Python 3.11–3.13 birim testleri.
- **API değişiklik kontrolü** (`e2e.yml`): her gün canlı okuma testleri; API alan değiştirirse ya da force update
  gelirse haberiniz olur. Repo secret'ları: `FINTABLES_EMAIL`, `FINTABLES_PASSWORD`.
- **Yayın** (`publish.yml`): GitHub release yayınlanınca PyPI'a gönderir (PyPI Trusted Publishing, token gerekmez).
- **Docker** (`docker.yml`): GitHub release yayınlanınca `ghcr.io/sinanerdinc/fintables` image'ını oluşturup yükler.

## Yasal Uyarı (Disclaimer)

> **Önemli:** Bu proje tamamen **eğitim ve kişisel kullanım amacıyla** geliştirilmiş açık kaynaklı gayriresmi bir araçtır. 
> 
> - Fintables (Fintables Bilişim Teknolojileri A.Ş.) ile hiçbir resmi bağı, ortaklığı veya sponsorluğu yoktur.
> - Bu araç finansal tavsiye, yatırım tavsiyesi veya alım-satım önerisi sunmaz.
> - Verilerin doğruluğu, güncelliği veya eksiksizliği konusunda herhangi bir garanti verilmez. Veri sağlayıcısından alınan verilerin kullanımında doğabilecek her türlü sorumluluk kullanıcıya aittir.
> - Yazılım "olduğu gibi" (AS IS) sunulmaktadır; yazar ve geliştiriciler doğabilecek doğrudan veya dolaylı hiçbir zarardan sorumlu tutulamaz.

## Lisans

Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır.



