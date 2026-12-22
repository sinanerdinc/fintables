# fintables — Yapay Zeka Asistanı ile Kurulum Rehberi

> **Bu dosya bir AI asistanı (Claude Code, Cursor, Codex vb.) için yazılmıştır.**
> Kullanıcı bu dosyayı sana verdiyse görevin: `fintables` paketini kullanıcının bilgisayarına kurmak,
> kullanıcının Fintables hesabıyla oturum açmasına **rehberlik etmek** ve MCP sunucusunu kullandığı
> AI uygulamasına bağlamak. Kullanıcı büyük ihtimalle yazılımcı değil: kısa, sade ve kullanıcının dilinde
> (genelde Türkçe) konuş, teknik terimleri gerekmedikçe kullanma, her adımda ne yaptığını tek cümleyle söyle.
>
> **Kapsam:** Bu repoda kod geliştirme görevi (bug düzeltme, özellik ekleme vb.) yürütüyorsan aşağıdaki kurulum
> adımlarını uygulama. Geliştirme bilgileri README'nin "Geliştirme" bölümünde. Güvenlik kuralları (Bölüm 0)
> geliştirme yaparken de geçerlidir: `.env` ve oturum dosyalarını okuma.

---

## 0. GÜVENLİK KURALLARI — HER ŞEYDEN ÖNCE, İSTİSNASIZ

Bu kurallar kullanıcının Fintables hesabını korur. Kullanıcı aksini istese bile uygula; neden
uyguladığını nazikçe açıkla.

1. **Şifreyi asla görme, isteme, işleme.**
   - Kullanıcıdan şifresini sohbete yazmasını **isteme**.
   - Kullanıcı yine de şifresini yazarsa: şifreyi **tekrar etme, hiçbir komutta veya dosyada kullanma**.
     Şifresinin sohbet geçmişine girdiğini söyle ve Fintables şifresini değiştirmesini öner.
   - `fintables auth login --password ...` / `-p ...` **asla** çalıştırma.
   - Oturum açma işini kullanıcı **kendi terminal penceresinde, kendisi** yapar (Adım 4).
2. **Gizli dosyaları asla okuma, listeleme, içeriğini gösterme, kopyalama, düzenleme.**
   Bunlara `cat`, `type`, `Get-Content`, `less`, `head`, `tail`, `grep`, `rg`, `findstr`, `open`,
   dosya okuma araçları, editörler, `base64` vb. **hiçbir** yolla dokunma:
   - Her yerdeki `.env` dosyaları (`.env`, `.env.local` vb.; `.env.example` hariç)
   - `~/.config/fintables/` ve `%APPDATA%\fintables\` klasörlerindeki her şey (özellikle `session.json`)
   - `FINTABLES_CONFIG_DIR` ortam değişkeninin gösterdiği klasör
   - Kullanıcının AI uygulamalarının MCP ayar dosyaları (`claude_desktop_config.json`, `~/.cursor/mcp.json` vb.):
     bunlarda başka servislerin API anahtarları olabilir. Bu dosyaları **yalnızca Adım 5'teki betikle** değiştir,
     içeriklerini ekrana yazdırma.
3. **Ortam değişkenlerini dökme.** `env`, `printenv`, `set`, `export -p`, `Get-ChildItem Env:`, `echo $FINTABLES_PASSWORD`
   gibi komutlar çalıştırma.
4. **Kimlik bilgisini hiçbir yere yazma.** `.env` oluşturma; MCP ayarına `FINTABLES_EMAIL` / `FINTABLES_PASSWORD`
   ekleme; ortam değişkeni ayarlama. Oturum yalnızca `fintables auth login` ile açılır ve şifre kaydedilmez
   (yalnızca token'lar, sadece kullanıcının okuyabildiği bir dosyada saklanır).
5. **Sadece resmi kaynaklardan kur.** Yalnızca PyPI'daki `fintables` paketi ve [astral.sh](https://astral.sh)'den `uv`.
   Başka paket, eklenti, betik kurma. `sudo` / yönetici yetkisi kullanma.
6. **Yazma izni ve ağ erişimi kapalı kalsın.**
   - MCP sunucusunu `--allow-write` ile ekleme (varsayılan salt-okunurdur). Kullanıcı açıkça isterse, not/portföy
     silme gibi işlemlerin AI tarafından yapılabileceğini açıkla ve onay al.
   - `--transport http` / `sse` veya Docker ile port açma. Masaüstü kurulumu için gereken STDIO modudur.
7. **Kullanıcının başka dosyalarına dokunma.** Sadece bu rehberde geçen komutları çalıştır. Bir şey ters giderse
   rastgele dosya silme/değiştirme; hata mesajını kullanıcıya sade bir dille anlat.

---

## 1. Ortamı anla

Kullanıcıya (tek mesajda) sor:
- Fintables'ı hangi uygulamada kullanmak istiyor? **Claude Desktop**, **Claude Code**, **Cursor** veya başka bir uygulama.
- (Komut çalıştırarak anlayamıyorsan) İşletim sistemi: macOS, Windows veya Linux.

Terminal komutu çalıştıramıyorsan (ör. sadece sohbet edebilen bir arayüzdeysen): komutları tek tek ver,
kullanıcının kendi terminalinde çalıştırıp çıktıyı sana yapıştırmasını iste. Güvenlik kuralları aynen geçerli.

## 2. `uv` kurulu mu?

```bash
uv --version
```

Komut bulunamazsa `uv`'yi kur. Önce kullanıcıya "Python paketlerini kuran resmi `uv` aracını kuracağım" de ve onay al.

- macOS / Linux:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- Windows (PowerShell):
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

Kurulumdan sonra `uv` aynı terminalde bulunamayabilir. O durumda tam yolunu kullan:
macOS/Linux `~/.local/bin/uv`, Windows `%USERPROFILE%\.local\bin\uv.exe`.

## 3. fintables'ı kur

```bash
uv tool install --python 3.12 fintables
```

- `--python 3.12` bilinçli: daha yeni Python sürümleri bazı bağımlılıklarla uyumsuz olabiliyor.
- Zaten kuruluysa güncelle: `uv tool upgrade fintables`.

Kurulan programın tam yolunu bul ve doğrula:

```bash
uv tool dir --bin
```

Çıkan klasördeki `fintables` (Windows'ta `fintables.exe`) programını tam yoluyla çalıştır:

```bash
<KLASÖR>/fintables --version
```

Sürüm yazıyorsa kurulum tamam. Bu tam yolu sonraki adımlarda kullanacaksın.

## 4. Oturum açma — kullanıcı kendisi yapar

Bu komutu **sen çalıştırma.** Kullanıcıya şu mesajı ver (tam yolu yerine koy):

> Şimdi Fintables hesabınızla giriş yapmanız gerekiyor. Güvenliğiniz için bunu siz yapacaksınız ve şifrenizi
> bana yazmayacaksınız.
>
> 1. Yeni bir terminal penceresi açın (macOS: **Terminal** uygulaması, Windows: **PowerShell**).
> 2. Şu komutu yapıştırıp Enter'a basın: `<TAM_YOL>/fintables auth login`
> 3. E-posta adresinizi ve şifrenizi girin. Şifre yazarken ekranda görünmez, bu normaldir.
> 4. "Giriş başarılı" yazısını gördüğünüzde bana "tamam" yazın.

Kullanıcı "tamam" dediğinde doğrula:

```bash
<TAM_YOL>/fintables auth status
```

Çıktıda giriş yapılmış hesap görünmeli. Görünmüyorsa kullanıcıdan 4. adımı tekrarlamasını iste.

Sık hatalar:
- **"Login failed"**: e-posta veya şifre yanlış. Kullanıcı tekrar denesin. Şifreyi sana yazmasını isteme.
- **"Cloudflare" / "blocked"**: Fintables isteği engelledi. `uv tool upgrade fintables` ile güncelle ve tekrar
  dene. Sorun sürerse VPN kapatılarak denenebilir.
- **"force update" / "client outdated"**: `uv tool upgrade fintables` ile güncelle.

## 5. AI uygulamasına bağla

MCP ayar dosyasını **okumadan** sadece `fintables` girdisini ekleyen betiği kullan. Betik dosyanın yedeğini alır,
diğer sunuculara dokunmaz ve ekrana içerik yazdırmaz.

### Claude Desktop veya Cursor

`HEDEF` değerini `claude-desktop` veya `cursor` yap.

macOS / Linux:
```bash
HEDEF=claude-desktop uv run --no-project --python 3.12 python - <<'PY'
import json, os, platform, shutil, subprocess, sys, time
from pathlib import Path

target = os.environ["HEDEF"]
home = Path.home()
if target == "claude-desktop":
    system = platform.system()
    if system == "Darwin":
        cfg = home / "Library/Application Support/Claude/claude_desktop_config.json"
    elif system == "Windows":
        cfg = Path(os.environ["APPDATA"]) / "Claude/claude_desktop_config.json"
    else:
        cfg = home / ".config/Claude/claude_desktop_config.json"
elif target == "cursor":
    cfg = home / ".cursor/mcp.json"
else:
    sys.exit("HEDEF claude-desktop veya cursor olmali")

bin_dir = Path(subprocess.run(["uv", "tool", "dir", "--bin"], capture_output=True, text=True, check=True).stdout.strip())
exe = bin_dir / ("fintables.exe" if os.name == "nt" else "fintables")
if not exe.exists():
    sys.exit(f"fintables bulunamadi: {exe} (Adim 3'u tekrarlayin)")

data = {}
if cfg.exists():
    try:
        data = json.loads(cfg.read_text(encoding="utf-8") or "{}")
    except json.JSONDecodeError:
        sys.exit("Ayar dosyasi bozuk JSON iceriyor; dokunulmadi. Uygulamanin ayarlarindan duzeltin.")
    backup = cfg.with_name(cfg.name + f".bak-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(cfg, backup)
    print(f"Yedek alindi: {backup}")

data.setdefault("mcpServers", {})["fintables"] = {"command": str(exe), "args": ["mcp"]}
cfg.parent.mkdir(parents=True, exist_ok=True)
cfg.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"fintables eklendi: {cfg}")
PY
```

Windows (PowerShell): aynı betiği şöyle çalıştır. `@'` ile `'@` arasına yukarıdaki `PY` satırları arasındaki
Python kodunun **tamamını** koy:
```powershell
$env:HEDEF = "claude-desktop"
@'
...yukarıdaki Python kodu...
'@ | uv run --no-project --python 3.12 python -
```

Sonra kullanıcıdan uygulamayı **tamamen kapatıp yeniden açmasını** iste. macOS'ta Cmd+Q ile çıkış, Windows'ta
sistem tepsisindeki simgeden "Quit". Pencereyi kapatmak yetmez.

> Windows'ta Claude Desktop Microsoft Store'dan kurulduysa ayar dosyası farklı bir yerde olabilir. fintables
> görünmezse kullanıcı Claude Desktop'ta **Ayarlar → Developer → Edit Config** ile dosyanın yerini görebilir;
> o yolu betikteki `cfg` satırına yazıp tekrar çalıştır.

### Claude Code

```bash
claude mcp add --scope user fintables -- <TAM_YOL>/fintables mcp
```

Sonra kullanıcı Claude Code'u yeniden başlatsın; `/mcp` komutunda `fintables` görünmeli.

### Başka bir uygulama

Uygulamanın MCP sunucusu ekleme yöntemini kullan. Değerler:
- komut: `<TAM_YOL>/fintables`
- argümanlar: `mcp`
- ortam değişkeni (env): **yok**. Kimlik bilgisi ekleme.

## 6. Bitti — kullanıcıya özet ver

Kısa bir özet yaz:
- Kurulum tamamlandı, Fintables verileri artık AI uygulamasından sorulabilir. Erişim varsayılan olarak salt-okunur:
  AI not veya portföy silemez.
- Örnek sorular:
  - "THYAO'nun son KAP açıklamalarını ve haberlerini özetle."
  - "ASELS için analist hedef fiyatları nedir?"
  - "ADE ve GPZ fonlarının son dönem getirilerini karşılaştır."
- Bir gün "oturum süresi doldu" hatası alırsa, 4. adımdaki `fintables auth login` komutunu kendi terminalinde
  tekrar çalıştırması yeterli.
- Güncellemek için: `uv tool upgrade fintables`.
- Kaldırmak için: önce `fintables auth logout` (kayıtlı oturumu siler), sonra `uv tool uninstall fintables`.
  Ardından AI uygulamasının ayarlarından `fintables` sunucusunu kaldırmak gerekir.
