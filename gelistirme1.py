"""Geliştirme 1: Memetik yerel arama (2-opt + Or-opt).

tur[i]   : i. sırada ziyaret edilen şehir
poz[s]   : s şehrinin turdaki sırası (tur dizisinin tersi)
komsu[s] : s şehrine en yakın 10 şehir, yakından uzağa sıralı
kuyruk   : incelenmeyi bekleyen şehirler (don't-look bits mantığı)
durum    : [kuyruğun başı, kuyruktaki şehir sayısı]
"""
import json
import random
import time

import numpy as np
from numba import njit

# Hocanın GA fonksiyonları kopyalanmadan, doğrudan notebook'tan alınır.
_hucreler = json.load(open("baslangic.ipynb", encoding="utf-8"))["cells"]
exec("".join(_hucreler[4]["source"]))


def komsu_listesi(D, k=10):
    """Her şehir için en yakın k şehri bulur (şehrin kendisi hariç)."""
    uzaklik = D.astype(np.int64)
    np.fill_diagonal(uzaklik, np.iinfo(np.int64).max)
    return np.argsort(uzaklik, axis=1, kind="stable")[:, :k].astype(np.int64)


@njit
def kuyruga_ekle(sehir, kuyruk, kuyrukta, durum):
    """Şehri, zaten kuyrukta değilse sona ekler."""
    if not kuyrukta[sehir]:
        kuyruk[(durum[0] + durum[1]) % len(kuyruk)] = sehir
        kuyrukta[sehir] = True
        durum[1] += 1


@njit
def kuyruktan_al(kuyruk, kuyrukta, durum):
    """Kuyruğun başındaki şehri çıkarır."""
    sehir = kuyruk[durum[0]]
    durum[0] = (durum[0] + 1) % len(kuyruk)
    durum[1] -= 1
    kuyrukta[sehir] = False
    return sehir


@njit
def ters_cevir(tur, poz, i, j):
    """i. sıradan j. sıraya kadar olan parçayı ters çevirir.

    Tur kapalı olduğu için bir parçayı çevirmekle geri kalanını çevirmek
    aynı turu verir. Bu yüzden hangisi kısaysa o çevrilir.
    """
    n = len(tur)
    uzunluk = (j - i) % n + 1
    if 2 * uzunluk > n:
        i, j = (j + 1) % n, (i - 1) % n
        uzunluk = n - uzunluk
    for _ in range(uzunluk // 2):
        a, b = tur[i], tur[j]
        tur[i], tur[j] = b, a
        poz[b], poz[a] = i, j
        i = (i + 1) % n
        j = (j - 1) % n


@njit
def iki_opt_dene(a, tur, poz, D, komsu, kuyruk, kuyrukta, durum):
    """a şehri için turu kısaltan ilk 2-opt hamlesini uygular.

    a-b ve c-d kenarları çıkar, a-c ve b-d kenarları girer.
    Uzunluk değişimini (delta) döndürür; hamle yoksa 0.
    """
    n = len(tur)
    for yon in (1, -1):                       # 1: sonraki, -1: önceki komşu
        b = tur[(poz[a] + yon) % n]
        for c in komsu[a]:
            if D[a, c] >= D[a, b]:            # yeni kenar daha kısa değil
                break                         # liste sıralı, gerisi daha uzak
            d = tur[(poz[c] + yon) % n]
            delta = D[a, c] + D[b, d] - D[a, b] - D[c, d]
            if delta < 0:
                if yon == 1:
                    ters_cevir(tur, poz, poz[b], poz[c])
                else:
                    ters_cevir(tur, poz, poz[a], poz[d])
                for sehir in (a, b, c, d):
                    kuyruga_ekle(sehir, kuyruk, kuyrukta, durum)
                return delta
    return 0


@njit
def parcayi_tasi(tur, poz, i, L, u, ters):
    """i. sırada başlayan L şehirlik parçayı u şehrinden sonraya taşır.

    Aradaki şehirler L adım kaydırılır; iki yönden kısa olanı seçilir.
    """
    n = len(tur)
    parca = np.empty(L, tur.dtype)
    for k in range(L):
        parca[k] = tur[(i + (L - 1 - k if ters else k)) % n]
    sagda = (poz[u] - (i + L - 1)) % n        # parça ile hedef arası
    solda = n - L - sagda
    if sagda <= solda:
        for k in range(sagda):
            s = tur[(i + L + k) % n]
            tur[(i + k) % n] = s
            poz[s] = (i + k) % n
        bas = i + sagda
    else:
        for k in range(solda):
            s = tur[(i - 1 - k) % n]
            tur[(i + L - 1 - k) % n] = s
            poz[s] = (i + L - 1 - k) % n
        bas = i - solda
    for k in range(L):
        tur[(bas + k) % n] = parca[k]
        poz[parca[k]] = (bas + k) % n


@njit
def or_opt_dene(a, tur, poz, D, komsu, kuyruk, kuyrukta, durum):
    """a ile başlayan ya da biten 1-3 şehirlik parçayı daha iyi yere taşır.

    Parça p ile q arasından çıkar, komşu iki şehir c ile d arasına girer.
    a ucu c'ye, diğer uç e ise d'ye bağlanır.
    """
    n = len(tur)
    for L in (1, 2, 3):
        for a_basta in (True, False):
            i = poz[a] if a_basta else (poz[a] - L + 1) % n
            son = (i + L - 1) % n
            e = tur[son] if a_basta else tur[i]
            p, q = tur[(i - 1) % n], tur[(son + 1) % n]
            kazanc = D[p, tur[i]] + D[tur[son], q] - D[p, q]
            for c in komsu[a]:
                if D[a, c] >= kazanc:
                    break
                if (poz[c] - i) % n < L:      # c parçanın içinde
                    continue
                for yon in (1, -1):
                    d = tur[(poz[c] + yon) % n]
                    if (poz[d] - i) % n < L:  # d parçanın içinde
                        continue
                    delta = D[a, c] + D[e, d] - D[c, d] - kazanc
                    if delta < 0:
                        u = c if yon == 1 else d
                        # Yeni sıra: c a..e d (yon=1) ya da d e..a c (yon=-1)
                        ters = a_basta != (yon == 1)
                        parcayi_tasi(tur, poz, i, L, u, ters)
                        for sehir in (p, q, a, e, c, d):
                            kuyruga_ekle(sehir, kuyruk, kuyrukta, durum)
                        return delta
    return 0


@njit
def yerel_arama(tur, poz, D, komsu, kuyruk, kuyrukta, durum):
    """Kuyruk boşalana kadar 2-opt ve Or-opt uygular; toplam deltayı verir."""
    toplam = 0
    while durum[1] > 0:
        a = kuyruktan_al(kuyruk, kuyrukta, durum)
        while True:
            delta = iki_opt_dene(a, tur, poz, D, komsu, kuyruk, kuyrukta, durum)
            if delta == 0:
                delta = or_opt_dene(a, tur, poz, D, komsu, kuyruk, kuyrukta, durum)
            if delta == 0:
                break
            toplam += delta
    return toplam


@njit
def turu_iyilestir(tur, D, komsu):
    """Bütün şehirleri kuyruğa alıp turu yerinde iyileştirir."""
    n = len(tur)
    poz = np.empty(n, np.int64)
    for i in range(n):
        poz[tur[i]] = i
    kuyruk = tur.copy()
    kuyrukta = np.ones(n, np.bool_)
    durum = np.array([0, n])
    return yerel_arama(tur, poz, D, komsu, kuyruk, kuyrukta, durum)


def memetik_ga(D, komsu, seed=42, population_size=80, generations=250,
               mutation_rate=0.20, elite_count=2, t0=None, guvenlik=55.0):
    """Hocanın GA'sı; tek fark: her çocuk yerel aramayla iyileştirilir."""
    t0 = time.perf_counter() if t0 is None else t0
    rng = random.Random(seed)
    n = len(D)
    population = [nearest_neighbor(D)]
    population += [rng.sample(range(n), n) for _ in range(population_size - 1)]
    costs = [tour_length(p, D) for p in population]
    history, zaman = [min(costs)], [time.perf_counter() - t0]
    for nesil in range(generations):
        order = sorted(range(population_size), key=lambda i: costs[i])
        yeni = [population[i].copy() for i in order[:elite_count]]
        yeni_costs = [costs[i] for i in order[:elite_count]]
        while len(yeni) < population_size:
            p1 = tournament(population, costs, rng)
            p2 = tournament(population, costs, rng)
            cocuk = order_crossover(p1, p2, rng)
            cocuk = swap_mutation(cocuk, rng, mutation_rate)
            tur = np.array(cocuk, dtype=np.int64)
            uzunluk = tour_length(tur, D) + turu_iyilestir(tur, D, komsu)
            yeni.append(tur.tolist())
            yeni_costs.append(int(uzunluk))
        population, costs = yeni, yeni_costs
        history.append(min(costs))
        zaman.append(time.perf_counter() - t0)
        if zaman[-1] > guvenlik:
            print(f"UYARI: güvenlik süresi doldu, {nesil + 1}. nesilde durdu.")
            break
    best = min(range(population_size), key=lambda i: costs[i])
    return population[best], costs[best], history, zaman
