# GigaPack: instaliraj ga, igraj ga, mijenjaj ga

> [English](../en/gigapack.md) · **hrvatski** · [español](../es/gigapack.md) · [português](../pt/gigapack.md) · [français](../fr/gigapack.md)

GigaPack by MatoZanato je gotov svijet za **Football Life 2027**: 317 liga i 5.239 klubova, s
dresovima, grbovima, logotipima i semaforima. U igru ga stavlja **FL Mod Studio**. Sve što trebaš je
na ovoj stranici, redom. **Pročitaj svaki korak do kraja prije nego klikneš.** Ako vidiš nešto drugo
nego što piše pod **Trebaš vidjeti**, stani i pogledaj [7. Najčešće greške](#7-najčešće-greške).

> **Tri pravila koja ljudi najčešće krše:**
> 1. **Ne raspakiravaj GigaPack.** Mod Studio sam čita zip.
> 2. **Započni NOVU Master League** (New game). Continue na staroj karijeri nikad ne dobije nove lige.
> 3. **Igru pali zelenim gumbom Pokreni igru u Mod Studiju** (ili launcherom FL27), a ne dvoklikom
>    na `FL_2027.exe`.

## 1. Što trebaš

- **Football Life 2027 s updateom 1.2**, na Windowsu. Upali je jednom do glavnog izbornika, pa je
  zatvori. (Mod Studio 0.4.1 je testiran na 1.2.) GigaPack je samo za FL27, ne za Football Life 2026.
- **Slobodno mjesto:** zip ima oko 6,3 GB, a instalirani svijet zauzme još oko 7,5 GB na disku
  igre. Ondje ostavi barem 15 GB slobodno.
- **Dva preuzimanja** (oba besplatna):

| Datoteka | Link | md5 |
|---|---|---|
| FL Mod Studio 0.4.1 | [GitHub izdanje](https://github.com/Matozanato/FootballLife-new-leagues/releases/tag/modstudio-0.4.1) (`FL26ModStudio-0.4.1.zip`) | `d65f0bf516d9086fe703e92e0ca387a0` |
| GigaPack 1.0 | [MediaFire](https://www.mediafire.com/file/f6vthj3k0i0gers/GigaPack-1.0.zip/file) | `bbe4637e1bf1e7e49400869fcdb812d1` |

Jedina službena preuzimanja su ova i objava GigaPacka na našem [Discordu](https://discord.gg/StQqtk3G3M).
Ako si platio GigaPack, prevaren si.

**Je li preuzimanje cijelo?** Desni klik na `GigaPack-1.0.zip` → **Svojstva** (Properties):
veličina mora biti oko **6,28 GB** (6.750.536.745 bajtova). Manje znači da je preuzimanje stalo:
skini ga ponovno. Za sigurno, otvori **Command Prompt** u mapi sa zipom i upiši
`certutil -hashfile GigaPack-1.0.zip MD5`: mora pokazati `bbe4637e1bf1e7e49400869fcdb812d1`.

## 2. Instaliraj Mod Studio

1. Zatvori igru i njen launcher.
2. Desni klik na `FL26ModStudio-0.4.1.zip` → **Extract All...** → **Extract**, u zasebnu mapu (na
   primjer `Documents\FL26 Mod Studio`). Ovaj zip (Mod Studio) SE raspakira; GigaPack ne.
3. Otvori tu mapu i dvoklikni `FL26ModStudio.exe`. Ne pokreći ga iz zipa i ne vadi
   `FL26ModStudio.exe` iz njegove mape (`_internal` i `pack` moraju ostati uz njega).
4. Ako Windows kaže "Windows protected your PC": **More info** → **Run anyway**.

**Trebaš vidjeti:** otvori se prozor Mod Studija.

**Reci Mod Studiju gdje ti je igra:**

1. **5. Postavke** → **Pregledaj...**.
2. Odaberi mapu u kojoj je `FL_2027.exe` (glavna mapa igre, ne `SiderAddons` i ne neka mapa u njoj)
   → **Koristi ovu mapu**.
3. Prvi put Mod Studio raspakira tablice igre: minutu-dvije. Pričekaj.

**Trebaš vidjeti:** zelenu liniju `Nađeno: FL_2027.exe, Sider u ..., sider.ini.` Ako umjesto toga
vidiš popis s • ispred, on kaže što ne valja s tom mapom: najvjerojatnije si odabrao krivu.

## 3. Instaliraj GigaPack

1. **1. Početna** → **Uvezi zip svijeta**.
2. Odaberi `GigaPack-1.0.zip` (sam zip, kako si ga skinuo) → **Instaliraj svijet**.
3. Imao si GigaPack betu? Pita hoćeš li je zamijeniti: **Da** (saveovi se ne diraju).
4. **Čekaj.** Ovo je velik svijet: traje neko vrijeme, a prozor Mod Studija može na trenutak
   prestati odgovarati. **Ne zatvaraj ga**, završi sam.

**Trebaš vidjeti:** `✓ Spremno za igru: pritisni Pokreni igru, pa započni novu Master League` i
prozor **Spremno za igru** s popisom kvačica. Build ne treba. Ako piše **Skoro spremno**, nabraja
što treba popraviti: napravi što kaže.

Mod Studio ti može pokazati ove korake: **Pomoć** → **Instaliraj Modpack, korak po korak**.

## 4. Igraj

1. Klikni zeleni **Pokreni igru** gore desno u Mod Studiju. Pričekaj izbornik igre.
2. **Master League** → **New game** (ne Continue).
3. Na **Select Team** skrolaj: nove lige su pod svojim državama. Odaberi klub i igraj.

Nova karijera se pokreće otprilike minutu dulje nego u čistoj igri, a svaki dan nekoliko sekundi
dulje. To je normalno s 317 liga.

## 5. Mijenjaj GigaPack (lige, klubovi, igrači, dresovi)

GigaPack dolazi gotov, pa ga prvo moraš omogućiti za uređivanje. Onda ga mijenjaš i ponovno gradiš.
**Radi ovim redom**: što promijeniš prije koraka 3, ne ostaje.

1. **Zatvori igru.**
2. **2. Moj svijet**: kartica GigaPacka mora biti zelena (u igri). Ako nije, klikni **Aktiviraj** na
   njenoj kartici.
3. **Omogući uređivanje...** gore na **2. Moj svijet** → **Da**. Mod Studio prvo kopira cijeli svijet
   (pa treba otprilike još toliko slobodnog mjesta), a onda ga možeš mijenjati.
4. Promjene radiš na karticama **2. Moj svijet**:
   - **Lige**: makni ligu (odaberi je → **Ukloni**; više odjednom: **Više → Ime svijeta i
     datoteka...**, odaberi ih s Ctrl+klik, pa **Ukloni**), dodaj ligu ili je promijeni
     (**Uredi ligu...**).
   - **Klubovi**: odaberi ligu, pa **Uredi klub** (ime, grb, slika trenera, stadion).
   - **Igrači**: **Ocjena** i **Ime** igrača; **Dovedi igrače...** i **Transfer u...** sele igrače
     između klubova.
   - **Dresovi** i **Stadioni**.

   Ništa od toga još nije u igri.
5. Kartica **Gradnja** → **Izgradi i instaliraj**. Ovako velik svijet traje nekoliko minuta: čekaj
   dok ne kaže da je gotovo. Tek tada su promjene u igri.
6. **Pokreni igru** → **Master League** → **New game**. Karijera spremljena prije zadržava svijet s
   kojim je počela.

Mod Studio ti može pokazati ove korake: **Pomoć** → **Uredi Modpack, korak po korak**.

**Predomislio si se?** **4. Alati → Točke vraćanja** imaju GigaPack kakav je stigao: **Vrati ovu
kopiju** ga opet napravi gotovim svijetom.

Svaka stranica i opcija u dubinu: [upute](mod-studio-guide.md).

## 6. Updatei, drugi svijet, čista igra

- **Novi Mod Studio:** **Pomoć → Provjeri ažuriranja...** → **Skini i instaliraj**. Zatim
  **1. Početna → Instaliraj sada**.
- **Nova verzija GigaPacka:** napravi [3. Instaliraj GigaPack](#3-instaliraj-gigapack) s novim
  zipom. Pita hoćeš li zamijeniti stari: **Da**. Zatim **nova** Master League.
- **Drugi svijet u igri:** svaki svijet je kartica u **2. Moj svijet**; zelena je u igri.
  **Aktiviraj** na drugoj kartici stavi taj svijet u igru. Svaki svijet čuva svoje karijere.
- **Natrag na čistu igru:** **Igra** → **Vrati Sider kakav je bio prije Mod Studija...** Ništa se ne
  briše. Karijere ostaju sa svijetom u kojem su napravljene.

## 7. Najčešće greške

| Što se dogodilo | Što napraviti |
|---|---|
| Raspakirao si GigaPack i kopirao njegove mape u igru | Obriši mape koje si raspakirao i kopirao (Mod Studio za njih ne zna), zadrži `GigaPack-1.0.zip` i napravi [3. Instaliraj GigaPack](#3-instaliraj-gigapack). Nisi siguran što si gdje kopirao? Otvori ticket (odjeljak 8) prije nego išta obrišeš. |
| Nema novih liga na Select Team | Nastavio si staru karijeru. Započni **novu** Master League (**New game**). Karijera započeta prije GigaPacka (ili na GigaPack beti) nikad ne dobije nove lige. |
| Dvokliknuo si `FL_2027.exe` | Zatvori igru i pokreni je zelenim **Pokreni igru** u Mod Studiju (ili launcherom FL27). |
| `... nije zip svijeta, paket liga ni NewLife baza` | Odabrao si krivu datoteku ili je zip pokvaren. Provjeri veličinu i md5 ([1. Što trebaš](#1-što-trebaš)) i skini ga ponovno ako se ne slažu. |
| `Nema dovoljno mjesta za kopiju svijeta ...` | Oslobodi mjesto na disku koji navodi, pa pokušaj ponovno. |
| `U SiderAddons nema sider.ini.` | Mod Studio gleda u krivu mapu. U **5. Postavke** odaberi mapu s `FL_2027.exe` ([2. Instaliraj Mod Studio](#2-instaliraj-mod-studio)). |
| Prozor Mod Studija je prestao odgovarati tijekom instalacije | Ne zatvaraj ga. Ovako velik svijet traje; nastavi sam. |
| Tvojih promjena nema u igri | Jesi li prvo kliknuo **Omogući uređivanje...**, a na kraju **Izgradi i instaliraj**? Zatim **nova** Master League ([5. Mijenjaj GigaPack](#5-mijenjaj-gigapack-lige-klubovi-igrači-dresovi)). |
| **1. Početna** kaže da je drugi mod ili DLL zaustavio neki naš modul | Napravi što kaže: navodi modul ili DLL (na primjer `dinput8.dll`) i što maknuti iz mape igre. |
| Igra pada pri pokretanju | Pokreni je još jednom s **Pokreni igru**. Ako i dalje pada: **Igra** → **Pokreni igru bez modova (sigurni način)...** da vidiš radi li sama igra, pa otvori ticket (odjeljak 8). |
| Nestala ti je stara karijera (od prije GigaPacka) | Čuva se sa svijetom u kojem je napravljena: **2. Moj svijet** → **Aktiviraj** na kartici tog svijeta je vraća. |

## 8. I dalje zapelo?

1. U Mod Studiju: **4. Alati → Dijagnostika → Pokreni provjere → Kopiraj izvještaj.**
2. Na našem [Discordu](https://discord.gg/StQqtk3G3M): **#support** → **Open a support ticket** u
   prikvačenoj poruci. Pošalji izvještaj, skrinšot, `sider.log` i `sider.ini` (oba otvara izbornik
   **Igra**). Prvo pročitaj prikvačenu poruku: tamo je većina odgovora.

Što GigaPack još ne može, poznati problemi, što je testirano i tko ga je napravio:
[GigaPack: detalji i zasluge](../../docs/gigapack.md) (na engleskom).
