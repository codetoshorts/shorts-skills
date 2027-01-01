# Animated Shorts with Claude for free

I built this skill myself. It took hours and hours of work, for one reason: so you can make Shorts in the Ricks Clips style without paying a cent. It's for you.

A **skill** is a file with the sets, the cast, and the instructions Claude needs. A **prompt** is the instruction you type to Claude.

Five steps. Copy each prompt with the button in its corner.

## Step 1 · Give Claude the skill

1. Just one file: download it, and don't unzip it.

   <a href="https://github.com/codetoshorts/shorts-skills/raw/download-3d-world/shorts-3d-world.zip"><img src="img/zip.png" width="420" alt="Download shorts-3d-world.zip"></a>

   **Only if you download it with Safari, on a Mac.** Using Chrome or another browser? Skip this. Safari may unzip the file on its own, and here's the fix:

   1. Open Safari. At the top left, next to the Apple logo, click **Safari › Settings…**
   2. Go to the first tab, **General**.
   3. At the very bottom, uncheck **Open “safe” files after downloading**.
   4. Download the file again. Give Claude the one that ends in **.zip**, not the folder.

2. On a computer, go to [claude.ai](https://claude.ai) and make a free account.
3. Click your name, bottom left. **Settings › Capabilities**. Make sure **Code execution and file creation** is on (on some accounts, **Create and edit files**).
4. Start a new chat, drag in the file, and let it finish uploading.
5. Copy prompt 1, paste it, and send it.

### Prompt 1. Open the skill

```text
I'm attaching a file. Open shorts-3d-world.zip, follow its SKILL_EN.md,
and check that everything works. Don't write any programs or install
anything. When it says READY, tell me in one sentence.
```

Don't see READY? Check that switch, and try again in a new chat.

And stick to one chat: open another, and the file won't be there.

## Step 2 · Pick your story

### Prompt 2. Ask for stories

```text
Give me five Short ideas, the way SKILL_EN.md explains in “If they ask
for ideas”. True stories: someone does something that looks like a
mistake, someone else laughs at it and, at the end, a reason nobody sees
coming. Include a link to the source. Don't do anything else: wait for
me to pick.
```

### Prompt 3. Pick yours

Like one? Paste this prompt with its number. Change the 3 to the number of your favorite.

```text
I'm going with number 3. Make the photos, fix anything that looks wrong,
and show me the sheet. Don't make the video yet.
```

Don't? Ask for five more.

```text
Give me five more.
```

Already got your own? Just tell Claude, in your own words, in the blank.

```text
I have this idea: ___. Split it into scenes, make the photos, fix
anything that looks wrong, and show me the sheet. Don't make the video
yet.
```

## Step 3 · Fix it in the photos

Claude lays out your Short in panels: that's the sheet. Check the number in the corner of each photo: 2.1 means scene 2, first photo. If you like everything, skip to step 4.

### Prompt 4. Fix one scene

Fill in the two blanks: which scene and what changes. One prompt, one change.

```text
In scene ___, change this: ___. Don't touch anything else. Show me the
photos of that scene again.
```

## Step 4 · Give it a voice

### Prompt 5. Get the voice ready

```text
I want to give this Short a voice with ElevenLabs. I'll make the voice
on their website, so don't ask me for any keys.
1. Give me all the lines, in order, as one block of text I can copy. Put
   [short pause] between them. Then wait for me to attach the audio.
2. When I attach it, add it the way SKILL_EN.md explains in “With a
   voice” and show me the photos. Don't make the video yet.
```

Claude hands you every line, ready to copy. Now, over to ElevenLabs (the link's in the video description):

1. Make a free account.
2. Open **Text to Speech**.
3. Paste your lines.
4. Try out a few English voices and pick one.
5. Hit **Generate**, which is when your credits get used.
6. Download the audio.

Back to the same chat. Drag in the audio and send it. Claude shows you the photos again.

## Step 5 · Ask for the video

### Prompt 6. Ask for the video

```text
I like it. Make the video. If it says PAUSE, run the same command again
until it says FINISHED, without asking me. Then give me final.mp4 to
download and, in one block I can copy: a title that asks the question
without giving away the ending, a one-line description and three
hashtags.
```

When it says FINISHED, download `final.mp4`. If Claude goes quiet on you, type:

```text
continue
```

Hit your usage limit? The message tells you what time you can pick it back up, right in the same chat.

Want another Short? Same chat, five new stories, back to step 2.

## Get it on YouTube

1. On your computer, open [YouTube Studio](https://studio.youtube.com). No channel yet? Make one first: on YouTube, click your profile picture, then **Settings › Add or manage channel(s) › Create a channel**.
2. Top right, **Create › Upload videos**, and select `final.mp4`.
3. Paste the title Claude gave you. Below it, in the description, paste the line and the three hashtags.
4. Under **Audience**, pick **No, it's not 'Made for Kids'**, unless your Short is meant for kids.
5. Hit **Next** until you reach **Visibility**. Want it live now? **Public**, then publish. Rather pick the time? **Schedule**, then set the day and time.
6. What time? If you're starting from zero, go for seven to eight p.m. in your viewers' time zone.
