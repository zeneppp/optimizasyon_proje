"""Geliştirme 2: Bölgesel double-bridge mutasyonu (swap yerine).

Turun rastgele bir yerinde yan yana duran A ve B parçaları yer değiştirir:
    ... p [A] [B] q ...   ->   ... p [B] [A] q ...
Sonra yalnızca bozulan uçlar yerel aramayla onarılır. Tur uzadıysa geri alınır.
"""
import random
import time

import numpy as np
from numba import njit

from gelistirme1 import (kuyruga_ekle, komsu_listesi, nearest_neighbor,
                         order_crossover, swap_mutation, tour_length,
                         tournament, turu_iyilestir, yerel_arama)


@njit
def numba_tohumla(seed):
    """Numba'nın kendi rastgele üretecini seed'ler (NumPy'ninkinden ayrıdır)."""
    np.random.seed(seed)


@njit
def parcalari_degistir(tur, poz, i, LA, LB, D):
    """i. sırada başlayan A (LA şehir) ile hemen ardındaki B'nin yerini değiştirir.

    Uzunluk değişimini ve bozulan 6 uç şehri döndürür.
    """
    n = len(tur)
    toplam = LA + LB
    parca = np.empty(toplam, tur.dtype)
    for k in range(toplam):
        parca[k] = tur[(i + k) % n]
    p, q = tur[(i - 1) % n], tur[(i + toplam) % n]
    a1, a2, b1, b2 = parca[0], parca[LA - 1], parca[LA], parca[toplam - 1]
    for k in range(toplam):
        s = parca[(k + LA) % toplam]          # önce B, sonra A yazılır
        tur[(i + k) % n] = s
        poz[s] = (i + k) % n
    delta = (D[p, b1] + D[b2, a1] + D[a2, q]
             - D[p, a1] - D[a2, b1] - D[b2, q])
    return delta, (p, a1, a2, b1, b2, q)


@njit
def double_bridge_mutasyonu(tur, D, komsu, deneme, en_uzun=50):
    """Boz - onar - karşılaştır döngüsünü 'deneme' kez tekrarlar.

    Turu yerinde değiştirir, toplam uzunluk değişimini (<= 0) döndürür.
    """
    n = len(tur)
    en_uzun = min(en_uzun, (n - 2) // 2)
    poz = np.empty(n, np.int64)
    for i in range(n):
        poz[tur[i]] = i
    yedek_tur, yedek_poz = tur.copy(), poz.copy()
    kuyruk = np.empty(n, np.int64)
    kuyrukta = np.zeros(n, np.bool_)
    durum = np.array([0, 0])
    toplam = 0
    for _ in range(deneme):
        i = np.random.randint(0, n)
        LA = np.random.randint(1, en_uzun + 1)
        LB = np.random.randint(1, en_uzun + 1)
        delta, uclar = parcalari_degistir(tur, poz, i, LA, LB, D)
        for sehir in uclar:
            kuyruga_ekle(sehir, kuyruk, kuyrukta, durum)
        delta += yerel_arama(tur, poz, D, komsu, kuyruk, kuyrukta, durum)
        if delta > 0:                         # tur uzadı: geri al
            tur[:] = yedek_tur
            poz[:] = yedek_poz
        else:                                 # kabul: yedeği güncelle
            yedek_tur[:] = tur
            yedek_poz[:] = poz
            toplam += delta
    return toplam


def gelismis_ga(D, komsu, seed=42, population_size=80, generations=250,
                mutation_rate=0.20, elite_count=2,
                yerel_arama_acik=True, double_bridge_acik=True, deneme=100,
                yenileme_sabri=0,
                t0=None, guvenlik=55.0):
    """Hocanın GA'sı + ayrı ayrı açılıp kapatılabilen geliştirmeler.

    yenileme_sabri > 0 ise: en iyi tur bu kadar nesil boyunca iyileşmezse
    en iyi birey korunur, kalanlar rastgele turlarla yenilenir.
    """
    t0 = time.perf_counter() if t0 is None else t0
    rng = random.Random(seed)
    numba_tohumla(seed)
    n = len(D)
    population = [nearest_neighbor(D)]
    population += [rng.sample(range(n), n) for _ in range(population_size - 1)]
    costs = [tour_length(p, D) for p in population]
    history, zaman = [min(costs)], [time.perf_counter() - t0]
    durgun = 0
    for nesil in range(generations):
        order = sorted(range(population_size), key=lambda i: costs[i])
        yeni = [population[i].copy() for i in order[:elite_count]]
        yeni_costs = [costs[i] for i in order[:elite_count]]
        while len(yeni) < population_size:
            p1 = tournament(population, costs, rng)
            p2 = tournament(population, costs, rng)
            cocuk = order_crossover(p1, p2, rng)
            if not double_bridge_acik:
                cocuk = swap_mutation(cocuk, rng, mutation_rate)
            tur = np.array(cocuk, dtype=np.int64)
            uzunluk = tour_length(tur, D)
            if yerel_arama_acik:                                 # Geliştirme 1
                uzunluk += turu_iyilestir(tur, D, komsu)
            if double_bridge_acik and rng.random() < mutation_rate:  # Gel. 2
                uzunluk += double_bridge_mutasyonu(tur, D, komsu, deneme)
            yeni.append(tur.tolist())
            yeni_costs.append(int(uzunluk))
        population, costs = yeni, yeni_costs
        history.append(min(costs))
        durgun = 0 if history[-1] < history[-2] else durgun + 1
        if yenileme_sabri and durgun >= yenileme_sabri:          # Gel. 3
            en_iyi = population[costs.index(min(costs))]
            population = [en_iyi] + [rng.sample(range(n), n)
                                     for _ in range(population_size - 1)]
            costs = [tour_length(p, D) for p in population]
            durgun = 0
        zaman.append(time.perf_counter() - t0)
        if zaman[-1] > guvenlik:
            print(f"UYARI: güvenlik süresi doldu, {nesil + 1}. nesilde durdu.")
            break
    best = min(range(population_size), key=lambda i: costs[i])
    return population[best], costs[best], history, zaman
