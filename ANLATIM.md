# NRW1379 Genetik Algoritma: Sözlü Sınav Notları

## 1. Bir dakikalık özet

1379 şehrin hepsine bir kez uğrayıp başa dönen en kısa turu arıyoruz. Hocanın GA'sı 68860 buluyordu. İki geliştirme ekledik:

1. **Memetik yerel arama:** Çaprazlamadan çıkan her çocuğu 2-opt ve Or-opt ile onarıyoruz.
2. **Bölgesel double-bridge mutasyonu:** Turu küçük bir bölgede bozup onarıyoruz, uzadıysa geri alıyoruz.

Sonuç: **56731**. Optimum 56638 olduğuna göre fark 93 birim, yani **%0,164**.

## 2. Algoritmanın akışı

1. 80 birey oluştur: 1 Nearest Neighbor turu + 79 rastgele tur (hocanın kodu).
2. En iyi 2 bireyi yeni nesle aynen aktar (elitizm).
3. Rastgele 3 birey seç, en iyisi ebeveyn olsun. İki ebeveyn için iki kez yap (turnuva).
4. OX ile çocuk üret: 1. ebeveynden bir parça al, kalan şehirleri 2. ebeveynin sırasıyla doldur.
5. **Geliştirme 1:** Çocuğu 2-opt/Or-opt ile iyileştir.
6. **Geliştirme 2:** Çocuğa 100 kez boz-onar-karşılaştır uygula.
7. Popülasyon 80 olana kadar 3-6'yı tekrarla. Toplam 120 nesil çalıştır.

## 3. Elle çözülen örnekler

Kenar uzunlukları projedeki gibi en yakın tam sayıya yuvarlanır.

### 2-opt (6 şehir)

```
6(0,10)   5(10,10)   4(20,10)
1(0,0)    2(10,0)    3(20,0)
```

Tur: `1-2-5-4-3-6-1` → 10+10+10+10+22+10 = **72**

`2-5` ve `3-6` kenarları kesişiyor.

- Çıkan: `2-5` (10) + `3-6` (22) = 32
- Giren: `2-3` (10) + `5-6` (10) = 20
- **Delta = 20 - 32 = -12**

Aradaki `5-4-3` parçası ters döner: `1-2-3-4-5-6-1` = **60**. Kontrol: 72 - 12 = 60.

### Or-opt (7 şehir)

Yukarıdaki 6 şehre `7(15,0)` ekleyelim. 7, aslında 2 ile 3'ün tam ortasında.

Tur: `1-2-3-4-5-7-6-1` → 10+10+10+10+11+18+10 = **79**

7'yi 5-6 arasından alıp 2-3 arasına koyalım:

- Çıkan: `5-7` (11) + `7-6` (18) + `2-3` (10) = 39
- Giren: `5-6` (10) + `2-7` (5) + `7-3` (5) = 20
- **Delta = 20 - 39 = -19**

Yeni tur: `1-2-7-3-4-5-6-1` = **60**. Kontrol: 79 - 19 = 60.

### Bölgesel double-bridge (8 şehir)

```
8(0,10)   7(10,10)   6(20,10)   5(30,10)
1(0,0)    2(10,0)    3(20,0)    4(30,0)
```

Tur: `1-[4-5]-[2-3]-6-7-8-1` → 30+10+22+10+10+10+10+10 = **112**

p=1, A=[4,5], B=[2,3], q=6. A ile B'nin yerini değiştirelim:

- Çıkan: `1-4` (30) + `5-2` (22) + `3-6` (10) = 62
- Giren: `1-2` (10) + `3-4` (10) + `5-6` (10) = 30
- **Delta = 30 - 62 = -32**

Yeni tur: `1-2-3-4-5-6-7-8-1` = **80**. Kontrol: 112 - 32 = 80.

Bu örnekte hamle hemen kazandırdı. Gerçekte hamle çoğu zaman önce turu uzatır. Asıl kazanç, ardından gelen onarımın farklı ve daha kısa bir tura ulaşmasından gelir.

## 4. Kodda ne nerede?

| Fonksiyon | Görevi |
|---|---|
| `komsu_listesi` | Her şehrin en yakın 10 komşusunu bulur |
| `kuyruga_ekle`, `kuyruktan_al` | İncelenecek şehirleri tutar |
| `ters_cevir` | Bir parçayı ters çevirir, kısa tarafı işler |
| `iki_opt_dene` | Bir şehir için kısaltan ilk 2-opt hamlesini uygular |
| `or_opt_dene`, `parcayi_tasi` | 1-3 şehirlik parçayı daha iyi yere taşır |
| `yerel_arama` | Kuyruk boşalana kadar iki hamleyi dener |
| `turu_iyilestir` | Geliştirme 1: bütün şehirleri kuyruğa koyup yerel arama yapar |
| `parcalari_degistir` | A ve B parçalarının yerini değiştirir |
| `double_bridge_mutasyonu` | Geliştirme 2: boz, onar, karşılaştır, gerekirse geri al |
| `gelismis_ga` | Hepsini birleştiren GA |

`poz` dizisi `tur` dizisinin tersidir. `tur[5] = 12` ise `poz[12] = 5` olur.

## 5. Sonuçlar (seed 42-46)

| Deney | Seed 42 | Ortalama | Std. sapma |
|---|---|---|---|
| 1. Orijinal GA | 68860 | 68937,4 | 43,8 |
| 2. GA + Geliştirme 1 | 56788 | 56804,2 | 43,4 |
| 3. GA + Geliştirme 2 | 56738 | **56716,0** | 22,5 |
| 4. Nihai GA | **56731** | 56731,6 | 30,3 |
| Ek: GA yok | 56788 | 56749,8 | 47,0 |

**Dürüstçe söylenmesi gerekenler:**

- İki geliştirmeyi birleştirmek, yalnız Geliştirme 2'ye göre ortalamada daha iyi değil.
- GA'sız yöntem de çok iyi. GA ortalamada yalnızca 18,2 birim kazandırıyor.
- Bu farklar standart sapma kadar küçük ve elimizde yalnızca beş seed var.

## 6. Olası sorular ve cevaplar

**1. Orijinal GA neden iyi değildi?**
Başlangıçtaki Nearest Neighbor turu zaten 68964'tü. GA 250 nesilde yalnızca 104 birim kazandı. Diğer 79 birey rastgele olduğu için çaprazlama iyi turu bozuyordu ve bunu onaran bir adım yoktu.

**2. Memetik algoritma nedir?**
GA ile yerel aramanın birleşimidir. GA farklı bölgeleri araştırır, yerel arama her bireyi bulunduğu bölgede iyileştirir.

**3. Bu hâlâ GA mı?**
Evet. Popülasyon, turnuva seçimi, OX, mutasyon ve elitizm var. Ama kazancın çoğunu yerel arama ve double-bridge sağlıyor; bunu ek deneyle ölçtük.

**4. GA olmasa ne olurdu?**
Ortalama 56749,8 olurdu, nihai GA'da 56731,6. GA beş seed'in dördünde daha iyi, ama fark küçük. Tablodaki en kısa tek tur (56668) GA'sız yöntemden geldi.

**5. Delta hesabı nedir, neden önemli?**
2-opt yalnızca 4 kenarı ilgilendirir: ikisi çıkar, ikisi girer. 1379 kenarı yeniden toplamak yerine bu 4 değere bakarız. Mesafeler tam sayı olduğu için yuvarlama hatası birikmez. Sonucun tam hesapla aynı olduğunu test ettik.

**6. Neden 10 komşu?**
İyi turlarda şehirler genellikle yakınlarına bağlanır. 1378 aday yerine 10 adaya bakmak çok hızlıdır. Dezavantajı, nadiren daha uzaktaki iyi bir kenarı kaçırabilmesidir. 10 dışındaki değerleri denemedik.

**7. Don't-look bits ve kuyruk ne işe yarar?**
Çevresi değişmeyen bir şehirde yeni bir kazanç bulma ihtimali düşüktür. Bu yüzden yalnızca kenarı değişen şehirleri kuyruğa alırız.

**8. Ters çevirmede neden kısa taraf?**
Tur kapalı ve mesafeler simetrik. Bir parçayı çevirmekle geri kalanını çevirmek aynı turu verir. Böylece en fazla turun yarısını işleriz.

**9. Neden swap yerine double-bridge?**
Swap genellikle 4 kenarı bozar ve onarmaz. Bizim mutasyonumuz bozduktan sonra onarır, sonuç kötüyse geri alır. Yani mutasyon turu hiçbir zaman uzatmaz.

**10. Sizin hamleniz gerçekten double-bridge mi?**
Tam olarak değil. Klasik double-bridge 4 kenarı değiştirir. Biz iki komşu parçanın yerini değiştiriyoruz, bu 3 kenarı değiştirir ve or-3opt hamlesine karşılık gelir. Amacı aynıdır: 2-opt'un takıldığı yerden çıkmak. Bunu raporda da belirttik.

**11. Mutasyon oranını neden 1,0 yaptınız?**
Mutasyon kötü sonucu geri aldığı için her çocuğa uygulamanın riski yok. Ayar deneylerinde de 1,0 iyi sonuç verdi. Ayarı seed 1-6 ile yaptık, seed 42'yi kullanmadık.

**12. Aynı seed neden hep aynı sonucu veriyor?**
Arama saate göre değil, sabit nesil sayısına göre bitiyor. Python'un `random` üreteci ve Numba'nın kendi üreteci ayrı ayrı seed'leniyor. 55. saniyedeki sınır yalnızca güvenlik için var. Çok yavaş bir bilgisayarda devreye girerse sonuç değişebilir, bu durumda uyarı yazılır.

**13. Numba nedir, paralel mi çalışıyor?**
Python fonksiyonlarını makine koduna derler. `parallel=True` kullanmadık, tek işçi çalışıyor. Derleme süresini 60 saniyeye dahil ettik.

**14. Neden optimumu bulamadınız?**
Yöntem sezgisel, garanti vermez. Kalan fark %0,164. Daha güçlü bir yerel arama (Or-3opt, Lin-Kernighan) farkı azaltabilir.

**15. İşe yaramayan ne denediniz?**
İyileşme durunca popülasyonu yenilemeyi denedik. Dört seed'in ikisinde sonuç değişmedi, ikisinde kötüleşti; eklemedik.

**16. Yalnız Geliştirme 2 ortalamada daha iyiyken neden Deney 4'ü gönderdiniz?**
Gönderilecek yöntemi ve seed'i deneylerden önce belirlemiştik. Sonuca bakıp yöntem seçmek adil olmazdı. Aradaki fark da kesin bir üstünlük gösterecek kadar büyük değil.

**17. 2-opt varken Or-opt neden gerekli?**
Or-opt bir parçayı taşırken 3 kenarı değiştirir. 2-opt aynı sonuca ancak birkaç hamleyle ulaşabilir ve ara hamleler turu uzatıyorsa oraya hiç gidemez.

## 7. Sınavdan önce kendiniz deneyin

- Üç örneği kâğıtta yeniden çözün.
- `iki_opt_dene` içinde a, b, c, d şehirlerini çizerek gösterin.
- `double_bridge_mutasyonu` fonksiyonunda "geri al" satırlarını bulun ve neden gerekli olduklarını anlatın.
