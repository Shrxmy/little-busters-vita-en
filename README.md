# Little Busters! Converted Edition, PS Vita English patch

An unofficial English patch for the Japanese PS Vita release of **Little Busters! Converted Edition**
(PCSG00007). It carries the official English script from the Switch release over to the Vita.

**v0.9.5: everything planned is translated, but it still needs play testing.** It runs on a real Vita, and nobody has finished a full route with it yet.
If something looks wrong, please report it with a screenshot and the scene you were in.

<table>
  <tr>
    <td width="50%"><img src="docs/title.png" alt="The title screen"></td>
    <td width="50%"><img src="docs/opening.png" alt="The opening video introducing Yuiko Kurugaya in English"></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/dialogue-1.png" alt="Masato answers Riki: ...To fight."></td>
    <td width="50%"><img src="docs/dialogue-2.png" alt="Masato throws a punch at Kengo in the cafeteria"></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/baseball.png" alt="Rin's status screen and the batting order in English"></td>
    <td width="50%"><img src="docs/tutorial.png" alt="A minigame tutorial in English"></td>
  </tr>
</table>

*Screenshots from the patched game running in Vita3K.*

## Installing

You need:

- the Japanese game (PCSG00007) with **update 1.03** installed
- the [rePatch](https://github.com/dots-tb/rePatch-reDux0) plugin
- about 510 MB free on `ux0:`

| File | Size | For |
|---|---|---|
| `little-busters-vita-en-v0.9.5.zip` | 455 MB | **Most people.** Copy it to the Vita and play. |
| `xdelta-patcher-little-busters-v0.9.5.zip` | 21 MB | Builds the patch on a Windows PC from your own decrypted game. Leaves out the two English videos. |

You only need one of them.

1. Copy the `rePatch` folder to `ux0:`.
2. Close the game completely if it was running, then start it.

Always copy the whole folder. `eboot.bin` and the `.PAK` files belong together, and mixing versions crashes the game.
To remove the patch, delete `ux0:rePatch/PCSG00007`.

<details>
<summary>Using the small patcher</summary>

1. Put these decrypted files in one folder: `BATTLE`, `BGCG`, `GM`, `OTHCG`, `PT` and `SCRIPT.PAK` from the game,
   and `PARTS.PAK` from update 1.03. In VitaShell, press △ on the game's folder and choose *Open decrypted* to copy them.
2. Drag that folder onto `apply.bat`.
3. Copy the `rePatch` folder it makes to `ux0:`.

</details>

## What's in English

| Part | State |
|---|---|
| Story, choices, speaker names, mail | English |
| Battles, items, titles, baseball, minigames | English |
| Menus, settings and prompts | English |
| Opening and ending videos | English, from the Switch release |
| Credits | English, except five names and one company with no official spelling |
| Title logo | Japanese, as in the official English version |
| Trophies, and small print inside some artwork | Japanese |

The game keeps its Japanese button layout: **○ confirms and ✕ goes back.**

## Where the English comes from

The words are the published localization's, not the output of a bulk machine translation. Of about 108,000 lines
of story text, around 260 were written or shortened for this patch, because the Vita version has a line the Switch
doesn't, or because the official line didn't fit in the text box.

These parts were also made for the Vita version:

- some battle, menu and baseball texts, where the official wording was missing or too long
- the tutorial pictures, song list, song cards and scrolling credits, redrawn with official wording where it exists
- three credits headings: Development Assistance, Technical Producer and Production Assistant

The cast list follows the Switch release, so a few voice actors are credited under different names than on the
Japanese Vita version.

## Building

Only needed if you want to change the patch. You need Python 3 with numpy and Pillow, Windows for its fonts, and your
own copies of both games.

1. Make a `vita/` folder with these decrypted files:
   - `SCRIPT`, `FONT`, `BATTLE`, `PT`, `GM`, `OTHCG` and `BGCG.PAK` from the game
   - `PARTS.PAK` and `sce_module/libult.suprx` from update 1.03
   - `eboot.bin.elf`, which is update 1.03's `eboot.bin` decrypted with FAGDec
2. Make a `switch/` folder with `SCRIPT`, `BATTLE`, `PT`, `GM` and `OTHCG.PAK` from the Switch game. `tools/nsp.py` can
   get them out of your own dump with your own console keys (it needs the `cryptography` package):

   ```sh
   python tools/nsp.py ls    <game.nsp> <keys folder>
   python tools/nsp.py romfs <game.nsp> <keys folder> <program.nca> <out folder>
   ```
3. Build, from the top folder of this repo:

   ```bat
   set PYTHONUTF8=1
   mkdir build
   python tools/pak.py switch/SCRIPT.PAK switch/script
   python tools/pairs.py    # Japanese and English lines from the Switch script
   python tools/align.py    # matches them to the Vita's lines
   python tools/build.py    # SCRIPT.PAK
   python tools/pics.py     # BATTLE.PAK, PARTS.PAK
   python tools/ball.py     # PT.PAK, GM.PAK
   python tools/oth.py      # OTHCG.PAK, BGCG.PAK
   python tools/eboot.py vita/eboot.bin.elf build/eboot.bin vita/libult.suprx
   ```

   `eboot.py` goes last, because the program keeps its own index of the picture archives.
4. Copy the `.PAK` files and `eboot.bin` from `build/` to `ux0:rePatch/PCSG00007/`.

To check a build:

```sh
python tools/check.py
python tools/echeck.py vita/eboot.bin.elf build/eboot.bin
python tools/tcheck.py vita/eboot.bin.elf
python tests/test_text.py
```

`echeck.py` always reports one `BAD` at `0x1478d0`. It's a false alarm.

The two videos are the Switch's `OP00_en.webm` and `EDAL_en.webm`, converted with ffmpeg to 960x544 H.264 and saved as
`movie/OP00.mp4` and `movie/EDAL.mp4`.

**Fixing a line:** every line written for this patch is in [`translation/`](translation), as Japanese or official English
on the left and the patch's text on the right. `manual.tsv` has the missing lines, `short.tsv` the shortened ones and
`eboot.tsv` the menu, battle and baseball texts.

## Tested so far

- **On a real Vita:** the game starts and plays through the opening, past the first fight between Rin and Masato.
- **In Vita3K:** the opening, choices, mail, battles, batting practice, a full baseball match, minigame tutorials,
  both videos and parts of all six endings.
- **Not seen in the game yet:** the filled-in song list, the shooting tutorial, and any route from start to finish.

## Credits

- **Key / VISUAL ARTS and PROTOTYPE:** the game
- **Fruitbat Factory, Yoshifumi Ishii, silent** and everyone behind the official English release: the script this patch carries over
- **wetor:** [LuckSystem](https://github.com/wetor/LuckSystem), whose notes explain the engine's archives and pictures
- **CelesteBlue and dots_tb:** [FAGDec](https://github.com/TeamFAPS/PSVita-RE-tools) and rePatch
- **VitaSDK:** the format for packing `eboot.bin`
- **switchbrew.org** and **SciresM's [hactool](https://github.com/SciresM/hactool):** the Switch file formats
- **Joshua MacDonald:** [xdelta](https://github.com/jmacd/xdelta), used by the small patcher

Playing on PSP instead? patr0805 made an English patch for that version.

*Little Busters!* is © Key / VISUAL ARTS. This is an unofficial fan project; please support the official releases.
