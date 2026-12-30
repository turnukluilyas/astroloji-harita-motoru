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
| `mode` | `natal` (varsayılan), `basic`, `transit` veya `solar` |
| `config` | İsteğe bağlı: `houses` (`P`, `W`, `K`...), `zodiac` (`Tropical`, `Sidereal`), `sidereal` (`LAHIRI`...), `node` (`True`, `Mean`) |
| `return` | `solar` için: `year`, `name`, `country`, `lat`, `lng`, `tz` |

Çıktıda gezegen konumları (`points`), ev başlangıçları (`houses`), açılar (`aspects`), element dağılımı (`elements`) ve SVG çizimleri (`svg`, `wheel`) bulunur. `solar` çıktısında dönüş anı (`local`, `utc`), her noktanın doğum haritasındaki evi (`natal_house`) ve iki haritanın birlikte çizimi (`both`) de vardır. Hata olursa `error` alanı döner.

## Lisans
AGPL-3.0-only, bkz. [LICENSE](LICENSE). Kerykeion ve libephemeris: © Giacomo Battaglia, AGPL-3.0.
