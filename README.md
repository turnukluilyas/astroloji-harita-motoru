# Astroloji harita motoru

[Kerykeion](https://github.com/g-battaglia/kerykeion) ile doğum haritası hesaplayan küçük bir komut satırı programı. Standart girişten JSON okur, standart çıkışa JSON yazar. Tek başına kullanılabilir.

## Kullanım
Python 3.12+ gerekir.

    pip install -r requirements.txt
    echo '{"name":"Ankara","country":"TR","lat":39.92,"lng":32.85,"tz":"Europe/Istanbul","year":2000,"month":1,"day":1,"hour":12,"minute":0}' | python chart.py

| Alan | Anlamı |
|---|---|
| `year`, `month`, `day` | Doğum tarihi |
| `hour`, `minute` | Doğum saati; bilinmiyorsa `null` |
| `lat`, `lng`, `tz` | Konum ve IANA saat dilimi |
| `name`, `country` | Çizimde görünen yer adı ve ülke kodu |
| `mode` | `natal` (varsayılan), `basic` veya `transit` |

Çıktıda gezegen konumları (`points`), açılar (`aspects`), element dağılımı (`elements`) ve SVG çizimleri (`svg`, `wheel`) bulunur. Hata olursa `error` alanı döner.

## Lisans
AGPL-3.0-only, bkz. [LICENSE](LICENSE). Kerykeion ve libephemeris: © Giacomo Battaglia, AGPL-3.0.
