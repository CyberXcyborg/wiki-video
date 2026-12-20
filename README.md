# Wiki Video

![Wiki Video: paste a Wikipedia link, get a 60-second video. Three drawn scenes: the Titanic, an octopus and the Emu War](docs/banner.jpg)

Paste a Wikipedia link. Get a finished 60-second vertical video with a story, drawn scenes, voice, music, sound effects and captions.

It runs on your own Mac, with no account and no cost. The internet is used only to read the article and fetch its free photos.

**[Website with the example video](https://cyberxcyborg.github.io/wiki-video/)**

Wiki Video is free. If it helps you, you can [buy me a coffee](https://buymeacoffee.com/cyberxcyborg).

## Example

[![Four scenes from the example video about the Emu War](docs/example-emu-war.jpg)](docs/example-emu-war.mp4)

**[Watch the example video](docs/example-emu-war.mp4)** (59 seconds, with sound). The program made it from the Wikipedia article [Emu War](https://en.wikipedia.org/wiki/Emu_War). This copy is compressed to keep the download small.

It also shows why you must watch a video before you publish it: at about 0:16 the field is on fire, but the article does not mention a fire.

Text facts: Wikipedia, "Emu War", [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Narration: AI voice (Kokoro). Animation: computer generated.

## What you need

- A Mac with an Apple chip (M1 or newer). 24 GB of memory is recommended; 16 GB is the minimum and has not been tested. Tested on macOS 26 only.
- 12 GB of free disk space
- [Homebrew](https://brew.sh)
- [Ollama](https://ollama.com/download), opened once

Windows, Linux and Intel Macs do not work.

## Install

Open Terminal and paste these lines one by one:

    git clone https://github.com/CyberXcyborg/wiki-video.git
    cd wiki-video
    sh install.command

This downloads about 8.5 GB: the AI model, the voice, the drawing browser and the Python parts. If it stops, run the last line again; finished steps are skipped.

If you downloaded the ZIP instead, macOS may refuse to open the files with a double-click. Use Terminal: type `sh `, drag `install.command` into the window and press Enter.

## Start the program

Do this every time you want to make a video. You install only once.

1. Open the `wiki-video` folder. If you used the lines above, it is in your home folder: in Finder press **Shift + Command + H**, then open `wiki-video`.
2. Double-click **`Start Wiki Video.command`**. A Terminal window opens, and then the page opens in your browser. If it does not, go to http://127.0.0.1:8765
3. Paste a Wikipedia link and press **Make video**.
4. Wait. On an M4 with 24 GB it takes 10 to 20 minutes. The small window shows what is happening.
5. Press **Download video**.
6. **Watch the whole video before you publish it.** The AI can get a fact or a picture wrong. See [Check before you publish](#check-before-you-publish).

Keep the Terminal window open while a video is being made. **To stop the program, close that window.**

You can also start it from Terminal:

    cd ~/wiki-video
    sh "Start Wiki Video.command"

### If something does not work

- **"Please run install.command first"**: the installation did not finish. Run `sh install.command` again.
- **"Ollama is not running"**: open the Ollama app and press **Make video** again.
- **macOS does not open the file**: this can happen with the ZIP download. Start it from Terminal as shown above.
- **macOS asks if Terminal may access a folder**: press **Allow**.
- **The page says the program is not running**: the Terminal window was closed. Start again at step 2.

## More about the videos

Without the page: `./make-video https://en.wikipedia.org/wiki/Emu_War`

Everything is saved in `videos/<topic>/`:

- `<topic>.mp4`: the video (1080 x 1920)
- `check-before-upload.md`: every spoken line next to the article sentences behind it
- `youtube-description.txt`: title, sources and photo credits
- `plan.json`: the script and the scenes

## Check before you publish

**Always watch the whole video before you publish it.** The program compares every line with the article, but an AI writes the text and plans the pictures, and **both can be wrong**. You are responsible for what you publish.

1. Watch the video from start to end with the sound on. Does every picture fit what the voice says?
2. Read `check-before-upload.md` and compare every line with the article.

To correct a line, change the text after `"say"` in `plan.json` and run `./make-video --plan videos/<topic>/plan.json`.

Wikipedia text is licensed CC BY-SA 4.0 and the photos have their own licenses. Put the credits from `youtube-description.txt` under your video.

## Options

    --voice female | male | british_female | british_male
    --seconds 45 to 75
    --model any model installed in Ollama (normal: gemma4:12b)

## How it works

1. `article.py` reads the article and finds photos that are free to use
2. `writer.py` picks facts, `story.py` writes the story and checks each line against the article, `scenes.py` plans one scene per line
3. `sound.py` records the voice and makes the music, `soundfx.py` makes the sound effects
4. `engine/` draws the scenes (`scene2d.js`: about 900 things and 21 actions) and films them frame by frame

Tests: `.venv/bin/python test/test_checks.py` and `.venv/bin/python test/test_plan.py`

## Remove it

Delete the folder, then run `ollama rm gemma4:12b`. The drawing browser is in `~/Library/Caches/ms-playwright`.

## License

The code in this repository is MIT. The installer downloads parts with their own licenses, among them Gemma 4 and Kokoro (Apache 2.0), Three.js (MIT), FFmpeg (LGPL/GPL) and phonemizer (GPL 3).

Not connected to Wikipedia or the Wikimedia Foundation.
