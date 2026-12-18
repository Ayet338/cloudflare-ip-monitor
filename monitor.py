import json
import os
import urllib.request

# Cloudflare'ın herkese açık resmi IP listesi adresleri
CLOUDFLARE_URLS = [
    "https://www.cloudflare.com/ips-v4",
    "https://www.cloudflare.com/ips-v6",
]

DATA_FILE = "data/cloudflare_ips.json"
SLACK_WEBHOOK_URL = os.environ.get("SLACK_WEBHOOK_URL")


def fetch_cloudflare_ips() -> list[str]:
    """Cloudflare IP adreslerini çeker ve sıralı tek bir liste döndürür."""
    ips = []
    headers = {"User-Agent": "Mozilla/5.0"}
    for url in CLOUDFLARE_URLS:
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=15) as response:
            text = response.read().decode("utf-8")
            ips.extend(line.strip() for line in text.splitlines() if line.strip())
    return sorted(set(ips))


def load_saved_ips() -> list[str]:
    """Yerelde kayıtlı son IP listesini okur."""
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_ips(ips: list[str]) -> None:
    """Yeni IP listesini JSON dosyasına kaydeder."""
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(ips, file, indent=2)


def send_slack_alert(added: list[str], removed: list[str]) -> None:
    """Ekleme veya silme olduğunda Slack'e bildirim gönderir."""
    if not SLACK_WEBHOOK_URL:
        print("Uyarı: SLACK_WEBHOOK_URL ortam değişkeni bulunamadı.")
        return

    lines = ["*Uyarı: Cloudflare IP listesi güncellendi*"]
    if added:
        lines.append("*Eklenenler:*\n" + "\n".join(f"• `{ip}`" for ip in added))
    if removed:
        lines.append("*Kaldırılanlar:*\n" + "\n".join(f"• `{ip}`" for ip in removed))

    payload = json.dumps({"text": "\n\n".join(lines)}).encode("utf-8")
    request = urllib.request.Request(
        SLACK_WEBHOOK_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        print(f"Slack bildirimi başarıyla gönderildi (Durum: {response.status})")


def main() -> None:
    current_ips = fetch_cloudflare_ips()
    saved_ips = load_saved_ips()

    # İlk çalıştırma: gereksiz bildirim atmadan listeyi referans olarak kaydet
    if not saved_ips:
        save_ips(current_ips)
        print(f"İlk çalıştırma: {len(current_ips)} adet IP adresi kaydedildi.")
        return

    added = sorted(set(current_ips) - set(saved_ips))
    removed = sorted(set(saved_ips) - set(current_ips))

    if added or removed:
        print(f"Değişiklik tespit edildi! Eklenen: {len(added)} | Kaldırılan: {len(removed)}")
        save_ips(current_ips)
        send_slack_alert(added, removed)
    else:
        print("Cloudflare IP listesinde herhangi bir değişiklik yok.")


if __name__ == "__main__":
    main()