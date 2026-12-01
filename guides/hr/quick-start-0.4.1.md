# FL Mod Studio 0.4.1 — brzi početak (FL26 i FL27)

> [English](../en/quick-start-0.4.1.md) · **hrvatski** · [español](../es/quick-start-0.4.1.md) · [português](../pt/quick-start-0.4.1.md) · [français](../fr/quick-start-0.4.1.md)

Sve što trebaš za početak s 0.4.1, redom. 0.4.1 je update s popravcima za 0.4.0. Svaka stranica i
opcija u dubinu je u [uputama](mod-studio-guide.md); gotov zip svijeta je u
[Instaliraj gotov paket](install-a-pack.md). Dolaziš s 0.3.0 ili starije? Pročitaj i
[brzi početak za 0.4.0](quick-start-0.4.0.md).

## 1. Prije ažuriranja

- **Spremi kopiju mape sa saveovima i stare mape Mod Studija**, kao i uvijek.
- **Nakon ažuriranja ponovno instaliraj module: 1. Početna → Instaliraj sada.** Puno popravaka
  je u našim modulima u igri.
- **FL27: saveovi League moda i Cup moda napravljeni s 0.4.0 ne učitavaju se u 0.4.1.** Ligu ili
  kup pokreni ispočetka. **Karijere u Master League nisu pogođene.**
- **Karijera koja traje zadržava ono što ima u svom saveu.** Nove lige, kupovi i klubovi
  ažuriranog svijeta dolaze samo u novoj Master League.
- **Football Life 2027: update 1.2.** 0.4.1 je testiran na FL27 s updateom 1.2.

## 2. Nabavi 0.4.1

**Imaš 0.4.0 ili 0.3.0:** **Pomoć → Provjeri ažuriranja...** → **Skini i instaliraj**. Mod Studio
se zatvori, stavi nove datoteke u svoju mapu i ponovno se pokrene.

**Prvi put, ili ručno:** skini `FL26ModStudio-0.4.1.zip` sa
[zadnjeg izdanja](https://github.com/Matozanato/FootballLife-new-leagues/releases/latest)
(md5 `d65f0bf516d9086fe703e92e0ca387a0`) i raspakiraj ga u zasebnu mapu (na primjer
`Documents\FL26 Mod Studio`). Ne pokreći ga iz zipa, a `_internal` i `pack` ostaju uz
`FL26ModStudio.exe`. Dvoklikni `FL26ModStudio.exe`. Ako Windows kaže "Windows protected your PC":
**More info** → **Run anyway**. Tvoje postavke, svjetovi i recepti su u `%APPDATA%\FL26ModStudio`,
pa ostaju.

**Izaberi igru:** **5. Postavke → Pregledaj...** → mapa s `FL_2026.exe` (FL26) ili
`FL_2027.exe` (FL27), ne `SiderAddons` → **Koristi ovu mapu**. Prvi put Mod Studio raspakira
tablice igre: minutu-dvije, pričekaj.

## 3. Tvoj svijet nakon ažuriranja

1. **1. Početna → Instaliraj sada** (moduli iz 0.4.1).
2. Svijet koji sam gradiš: **2. Moj svijet → Izgradi i instaliraj** jednom. Popravci u Buildu
   dođu u tvoj svijet na njegovom idućem Buildu.
3. Učitaj karijeru i igraj dalje (FL27 League mode i Cup mode: kreni ispočetka, odjeljak 1).

Gotovom svijetu iz zipa (GigaPack, Modpack) ne treba Build. Kad ti autor da novu verziju,
instaliraj novi zip isto kao prvi put (odjeljak 4).

## 4. GigaPack (Football Life 2027)

GigaPack by MatoZanato 1.0 je gotov svijet za **Football Life 2027**: 317 liga i 5.239 klubova, u
jednom zipu, instalira ga Mod Studio, bez Builda. Preuzimanja, md5, što još ne može i poznati
problemi: [GigaPack](../../docs/gigapack.md) (na engleskom).

Ukratko (FL27 s updateom 1.2; prvo zatvori igru i njen launcher):

1. Mod Studio 0.4.1 i mapa igre s `FL_2027.exe` (odjeljak 2).
2. Ne raspakiravaj GigaPack. **1. Početna → Uvezi zip svijeta** → odaberi `GigaPack-1.0.zip` →
   **Instaliraj svijet**. Pričekaj **Spremno za igru**. Ako piše **Skoro spremno**, nabraja što
   treba popraviti.
3. Zeleni **Pokreni igru** u Mod Studiju (ili launcher FL27, ne izravno `FL_2027.exe`) →
   **Master League** → **New game**. Nove lige dobiva samo nova Master League.

Nešto ne štima? [Najčešće greške s GigaPackom](../../docs/gigapack.md#most-common-mistakes) (na engleskom): raspakiran zip, stara karijera, kriva mapa, nedovršeno preuzimanje.

## 5. Novo u 0.4.1 i gdje je naći

| Što | Gdje |
|---|---|
| FL27: saveovi League moda i Cup moda opet se učitavaju (nakon ažuriranja kreni ispočetka) | — |
| Stranica Lige nalazi lige i po državi, a svaki kontinent se otvara i zatvara zasebno | **2. Moj svijet → Lige**, polje **Traži lige ili države** |
| CONMEBOL: **Automatski dodijeli kvalifikacijska mjesta** (mjesta Kolumbije iz cijele sezone) | **2. Moj svijet → Kupovi → Continental → CONMEBOL → Kvalifikacije** |
| Modul drugog moda koji zaustavlja neki naš modul je imenovan, uz upute što napraviti | **1. Početna** i **4. Alati → Dijagnostika**; module pališ i gasiš u **4. Alati → Lua moduli** |
| Provjera spremnosti imenuje paket kopački ili rukavica naveden ispod svijeta | **1. Početna** |

Uz to puno popravaka onoga što ste prijavili: momčad mjeseca u velikom svijetu, napadači na klupi
novog kluba, dresovi (Kit Server, Slotkits, tvoji dresovi), podijeljene lige, lica svih novih
igrača i drugo. Sve, s imenima onih koji su prijavili:
[changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md) (na engleskom).

## 6. Nešto ne valja?

1. **4. Alati → Dijagnostika → Pokreni provjere → Kopiraj izvještaj.**
2. Na našem [Discordu](https://discord.gg/StQqtk3G3M): **#support** → **Open a support ticket** u
   prikvačenoj poruci, s izvještajem, skrinšotom, `sider.log` i `sider.ini` (oba otvara izbornik
   **Igra**).

Poznati problemi: [poznati problemi](../../docs/known-issues.md#open-in-mod-studio-041-2026-11-28) ·
što se promijenilo: [changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md) ·
česta pitanja: [FAQ](../../docs/faq.md)
