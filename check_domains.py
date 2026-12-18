import ipaddress
import json
import os
import socket
from urllib.parse import urlparse

DATA_FILE = "data/cloudflare_ips.json"

# Kontrol edilecek turizmweb alan adları listesi (22 adet)
DOMAINS = [
    "https://yoltur.com",
    "elzemtravel.com.tr",
    "kasriarifanturizm.com",
    "destantour.com",
    "ismailsamet.com",
    "demo.turasistan.net",
    "ozmerveturizm.com.tr",
    "nizamturizm.com.tr",
    "rahleturizm.com",
    "hilaltours.com.tr",
    "metur.com.tr",
    "senkatur.com",
    "nameturizm.com",
    "cicekturizm.com",
    "kibleteyn.com",
    "aksatur.com",
    "asiltur.com.tr",
    "akilturizm.com",
    "verdeturizm.com.tr",
    "hudeybiye.com.tr",
    "mihverturizm.com",
    "4bilet.com",
]


def clean_domain(raw: str) -> str:
    """URL biçimindeki adreslerden yalnızca alan adını ayıklar."""
    if raw.startswith(("http://", "https://")):
        return urlparse(raw).hostname or raw
    return raw.strip().strip("/")


def load_cloudflare_networks() -> list:
    """Kayıtlı Cloudflare IP aralıklarını (CIDR) ağ nesnelerine çevirir."""
    if not os.path.exists(DATA_FILE):
        raise FileNotFoundError(
            f"{DATA_FILE} bulunamadı. Önce 'git pull' komutunu çalıştırın."
        )
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        cidrs = json.load(file)
    return [ipaddress.ip_network(cidr, strict=False) for cidr in cidrs]


def resolve_ips(domain: str) -> list[str]:
    """Alan adına ait IPv4 ve IPv6 adreslerini DNS üzerinden çözer."""
    try:
        infos = socket.getaddrinfo(domain, None)
        return sorted({info[4][0] for info in infos})
    except socket.gaierror:
        return []


def is_cloudflare_ip(ip_str: str, networks: list) -> bool:
    """Verilen IP adresinin Cloudflare aralıklarından birine ait olup olmadığını kontrol eder."""
    ip_obj = ipaddress.ip_address(ip_str)
    return any(ip_obj in network for network in networks)


def main() -> None:
    networks = load_cloudflare_networks()

    using_cf = []
    not_using_cf = []
    unresolved = []

    print("Alan adı kontrolü başlatılıyor...\n")

    for raw in DOMAINS:
        domain = clean_domain(raw)
        ips = resolve_ips(domain)

        if not ips:
            unresolved.append(domain)
            print(f"[ÇÖZÜLEMEDİ]  {domain}")
            continue

        matched_cf = any(is_cloudflare_ip(ip, networks) for ip in ips)
        ip_list = ", ".join(ips)

        if matched_cf:
            using_cf.append(domain)
            print(f"[CLOUDFLARE]  {domain} -> {ip_list}")
        else:
            not_using_cf.append(domain)
            print(f"[DİĞER]       {domain} -> {ip_list}")

    print("\n--- Özet ---")
    print(f"Cloudflare kullanan : {len(using_cf)}")
    print(f"Cloudflare olmayan  : {len(not_using_cf)}")
    print(f"Çözülemeyen (hata)  : {len(unresolved)}")


if __name__ == "__main__":
    main()