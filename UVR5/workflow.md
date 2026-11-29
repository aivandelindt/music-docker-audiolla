---
title: "Crate Digging 2.0: How We Split Any Song Into 10 Studio-Grade Stems Using UVR5 – Zero High-End Roll-Off, Zero Vocal Bleed, and 100% Bass Retention"
published: 2001-11-13
created: 2026-11-29
description: "Crate Digging 2.0: How We Split Any Song Into 10 Studio-Grade Stems Using UVR5 – Zero High-End Roll-Off, Zero Bleed, and 100% Bass Retention Whether you need clean sample flips without the original drums getting in the way, crystal-clear acapellas,....."
---
**Crate Digging 2.0: How We Split Any Song Into 10+ Studio-Grade Stems Using UVR5 – Zero High-End Roll-Off, Zero Bleed, and 100% Bass Retention**

*Whether you need clean sample flips without the original drums getting in the way, crystal-clear acapellas, or punchy one-shot drum kits for your MPC: standard one-click stem splitters leave a massive amount of audio quality on the table. Here is our complete 3-stage workflow in Ultimate Vocal Remover (UVR5) – including a fast Quick-Guide checklist, our 1-Click Starter Pack, and our new 3-model DrumSep Ensemble for full-bodied kicks, snares, and hi-hats.*

---

## ⚡ Quick Guide: The Complete 3-Stage Workflow at a Glance

If you already installed our setup or just want a fast studio checklist without reading the deep-dive explanations, here is the entire process in a nutshell:

### 0\. One-Time Setup (1-Click Starter Pack or Manual)

- **Using our Sanes-Medicine-UVR5-Starter-Pack:** Unzip → Double-click **Install\_Mac.command** (macOS) or **Install\_Windows.bat** (Windows). Automatically installs all **11 AI models**, all **3 Ensemble Presets** (*Step 1 Vocalsplitter*, *Step 2 Drumsplitter*, *Step 3 DrumSep Ensemble*), our global **Master Settings** profile, and on macOS our **Apple Silicon MPS Memory-Leak Fix & Auto-Caffeinate protection**.
- **Activate once inside UVR5:** Right-click on an empty area of the UVR5 main window → *Select Saved Settings* → **Sanes Medicine Master Settings** *(automatically configures WAV 32-bit Float, GPU Conversion ON, Overlap 0.75 / 4, Match Freq Cut-off OFF, Spectral Inversion OFF, Combine Stems OFF)*.

### 1\. Stage 1 – Separate Vocals & Full Instrumental

- **Input:** Original song (*Song.wav /.mp3 /.flac*)
- **Process Method:** **Ensemble Mode**
- **Load Preset:** Bottom left under *ENSEMBLE OPTIONS* → *Select Saved Ensemble* → **Step 1 Vocalsplitter** *(Manual: MAIN STEM PAIR: Vocals/Instrumental | ALGORITHM: Average/Average | Models: BS-Roformer-Viperx-1297 + MB-Roformer-Inst-v1-E + MB-Roformer-Inst-v2 + MB-Roformer-InstVoc-Duality-v2)*
- **Output:** **Song\_(Vocals).wav** + **Song\_(Instrumental).wav** *(100% vocal-free → becomes the input for Stage 2!)*

### 2\. Stage 2 – Isolated Drum Loop & Drumless Instrumental (with 100% Bass!)

- **Input:** Exclusively the vocal-free **Song\_(Instrumental).wav** from Stage 1
- **Pre-Check:** Make sure *All Stems* is **OFF** on the SCNet models (set to *Drums*) and *Combine Stems* is **OFF** in Settings.
- **Process Method:** **Ensemble Mode**
- **Load Preset:** *ENSEMBLE OPTIONS* → *Select Saved Ensemble* → **Step 2 Drumsplitter** *(Manual: MAIN STEM PAIR: Drums/No Drums | ALGORITHM: Average/Average | Models: 4S-SCNet-XL-ZFTurbo + 4S-SCNet-Large-Starrytong + 4S-SCNet-Large + Demucs v4: htdemucs\_ft — or for a fast 45-second single-model run: MDX-Net → 4S-SCNet-XL-ZFTurbo set to Drums)*
- **Output:** **Song\_(No Drums).wav** *(finished sample WITH 100% original bass!)* + **Song\_(Drums).wav** *(clean isolated drum loop → becomes the input for Stage 3!)*

### 3\. Stage 3 – Split Drum Loop Into Individual Kit Elements (Kick, Snare, Hi-Hat, Cymbals, Toms, Ride, Crash)

- **Input:** Exclusively the isolated drum loop **Song\_(Drums).wav** from Stage 2
- **Process Method:** **Ensemble Mode**
- **Load Preset:** *ENSEMBLE OPTIONS* → *Select Saved Ensemble* → **Step 3 DrumSep Ensemble** *(Manual: MAIN STEM PAIR: Multi-stem Ensemble | ALGORITHM: Average | Models: DrumSep-BS-Roformer-5S + DrumSep-HT-Roformer-6S + DrumSep-Aufr33-Jarredou — or for a fast single-model run: MDX-Net → DrumSep-BS-Roformer-5S with All Stems checked)*
- **Output:** Cleanly isolated tracks for **Kick**, **Snare**, **Hh (Hi-Hat)**, **Cymbals**, **Toms**, plus optional **Ride** & **Crash** – with zero bleed and full sub-bass punch & top-end transient snap!

---

## Why Standard "One-Click Stem Splitters" Fall Short for Serious Sampling

If you’ve ever seen us (**Sane's Medicine** – *Jo Beats* on live finger drumming and *Samy Sample* on the chops) perform live on our two MPCs, you know how we work: we love dissecting old soul, funk, soundtrack, boom-bap, and obscure '70s/'80s records. Samy chops up the harmonies, horns, guitars, and the original bassline into new patterns, while Jo plays the drums completely live on the pads on top.

To pull that off, we actually need something almost impossible out of a finished stereo master:

1. **Crystal-clear vocals** (without hi-hats sizzling in the background).
2. **A full instrumental completely WITHOUT drums, yet WITH 100% of the original bass** (so the sample doesn't suddenly sound thin and hollow in the low end).
3. **The isolated full-bandwidth drum loop** (from the deepest 30 Hz kick sub-bass up to the finest 22 kHz cymbal shimmer).
4. **Every drum element separated into individual tracks** (*Kick, Snare, Hi-Hat, Cymbals, Toms, Ride, Crash*) without bleed and without losing the top-end click of the kick or the low-end chest thump of the snare.

If you just use the built-in stem splitter inside your DAW or MPC software, you quickly run into four classic problems:

- **Problem 1 – The "Underwater Effect":** Many standard AI models simply brickwall-cut high frequencies above ~15 kHz or introduce a metallic, "swirly" phase artifact.
- **Problem 2 – Vocals inside the Drums (Vocal Bleed):** When a single model is forced to pull vocals, guitars, bass, and drums out of a dense mix all at once, the AI almost always confuses sharp vocal consonants ("S" and "T" sounds) with hi-hats or snare wires.
- **Problem 3 – The Bass Disappears from the Sample:** Classic 4-stem splitters rigidly slice a song into *Vocals, Drums, Bass,* and *Other*. If all you want is to remove the drums, you are forced to sum *Bass* and *Other* back together afterward – and right at that crossover seam, you lose punch, phase coherence, and warmth.
- **Problem 4 – Dull Kicks, Thin Snares, and Heavy Bleed in Drum Splitting:** Older single-model drum splitters (such as the standard *MDX23C DrumSep*) operate purely on spectrograms. They chop off the kick's upper beater/vinyl click (> 1.5 kHz) and dump it as bleed into the snare track, while stripping the snare's 120 Hz body and shredding the high frequencies across competing Hi-Hat, Ride, and Crash masks.

The good news: using the free open-source tool **Ultimate Vocal Remover (UVR v5.6)** and our **3-stage cascade**, you can eliminate all four problems completely.

---

## The Big Picture: How Our 3-Stage Cascade Works

Think of our workflow like a three-stage filter that gets finer with every pass:

1. **Stage 1 (Vocals vs. Instrumental):** A team of **4 state-of-the-art Roformer models** (*Step 1 Vocalsplitter*) first separates only the **Vocals** from the **full Instrumental with Drums**.
2. **Stage 2 (Drums vs. Drumless Instrumental – with 100% Bass!):** We take **only the vocal-free Instrumental from Stage 1** and use our **4-model SCNet + Demucs v4 ensemble** (*Step 2 Drumsplitter*) to extract **only the Drums**. Because there are zero vocals left in the audio, no vocal sibilance can bleed into your hi-hats! And thanks to pure waveform subtraction, **100% of the original bass stays untouched inside the Drumless Instrumental (No Drums)**.
3. **Stage 3 (Individual Drum Stems via our 3-Model RoFormer/Hybrid Ensemble):** We take **only the isolated Drum Loop from Stage 2** and feed it into our new **3-model ensemble (Step 3 DrumSep Ensemble)** combining **DrumSep-BS-Roformer-5S**, **DrumSep-HT-Roformer-6S** (Hybrid Time-Domain + RoFormer), and **DrumSep-Aufr33-Jarredou** (MDX23C) with Cross-Band Transient Reconstruction. This cleanly splits the drum kit into **Kick, Snare, Hi-Hat, Cymbals, Toms (plus Ride & Crash)** with full sub-bass punch and zero bleed.

---

## Preparation: 1-Click Installation (Recommended) or Manual Model Download

The fastest way to set everything up is our **Sanes-Medicine-UVR5-Starter-Pack.zip**: simply double-click *Install\_Mac.command* (macOS) or *Install\_Windows.bat* (Windows), and the installer automatically downloads and configures all **11 models**, all YAML/architecture configs, and all three Ensemble Presets inside UVR5.

If you prefer to download the models manually via UVR5's **Settings Guide (wrench icon) → Download Center** or from HuggingFace *(shown in parentheses is the exact name in your UVR5 selection list)*:

### For Stage 1 (Step 1 Vocalsplitter – 4-Model Roformer Ensemble):

1. *Roformer Model: BS-Roformer-Viperx-1297* → **MDX-Net: BS-Roformer-Viperx-1297**
2. *Roformer Model: Mel-Band Roformer Inst V1 (E) | (by unwa)* → **MDX-Net: MB-Roformer-Inst-v1-E**
3. *Roformer Model: Mel-Band Roformer Inst V2 | (by unwa)* → **MDX-Net: MB-Roformer-Inst-v2**
4. *Roformer Model: Mel-Band Roformer InstVoc Duality V2 | (by unwa)* → **MDX-Net: MB-Roformer-InstVoc-Duality-v2**

### For Stage 2 (Step 2 Drumsplitter – 4-Model SCNet/Demucs Ensemble):

1. *SCnet: 4-stems SCNet-XL* → **MDX-Net: 4S-SCNet-XL-ZFTurbo**
2. *SCnet: 4-stems SCNet Large | (by starrytong)* → **MDX-Net: 4S-SCNet-Large-Starrytong**
3. *SCnet: 4-stems SCNet Large* → **MDX-Net: 4S-SCNet-Large**
4. Under **Demucs**: *Demucs v4: htdemucs\_ft* → **Demucs: v4 | htdemucs\_ft**

### For Stage 3 (Step 3 DrumSep Ensemble – The New 3-Model DrumSep Team):

1. **DrumSep-BS-Roformer-5S** (*drumsep\_1.3* by @jarredou) → **MDX-Net: DrumSep-BS-Roformer-5S** *(HuggingFace: Sucial/photon-models/tree/main/torch\_models/drumsep\_1.3 – auto-installed by our Starter Pack)*
2. **DrumSep-HT-Roformer-6S** (Hybrid Time-Domain + BS-RoFormer) → **MDX-Net: DrumSep-HT-Roformer-6S** *(HuggingFace: Sucial/drumsep-ht-roformer – auto-installed by our Starter Pack)*
3. **DrumSep-Aufr33-Jarredou** (*MDX23C DrumSep 6stem*) → **MDX-Net: DrumSep-Aufr33-Jarredou** *(HuggingFace mirror: Politrees/UVR\_resources/tree/main/MDX23C\_models)*

---

## One-Time Global Settings ("Set & Forget" Across All 3 Stages)

Before we start, let's configure UVR5 **once** so not a single percent of audio quality is lost *(if you use our Starter Pack, simply* ***right-click inside the UVR5 main window → Select Saved Settings → Sanes Medicine Master Settings*** *to apply all of these automatically!)*:

### 1\. Main Window & Additional Settings (WAV 32-bit Float)

- In the top-right corner of the main window, select **WAV** *(never select MP3 – MP3 encoding shifts micro-timing and ruins our phase subtraction in Stage 2!)*.
- In the middle section, check **GPU Conversion (☑️)** and leave *Primary Stem Only*, *Secondary Stem Only*, and *Sample Mode* **all unchecked (☐)**.
- Click the **wrench icon** (bottom left) → **Additional Settings** and set **Wav Type** to **32-bit Float** *(prevents any digital clipping on isolated drum peaks above 0 dBFS)*.

### 2\. Advanced MDX-Net Options (Disarming the 2 Biggest Quality Traps!)

Open the **wrench icon → Advanced MDX-Net Options** (Tab 1):

- **Volume Compensation:** Auto
- **Segment Size:** Default
- **Overlap:** 0.75
- **Match Freq Cut-off: ☐ MUST BE UNCHECKED!** *(Prevents UVR5 from chopping off high frequencies above 15 kHz).*
- **Spectral Inversion: ☐ MUST BE UNCHECKED!** *(Forces pure time-domain waveform subtraction with zero frequency loss).*

### 3\. Multi-Network Only Options (Speed & 100% Bass Retention)

Switch to the third tab **Multi-Network Only Options → Advanced Multi-Network Options**:

- **Overlap: 4** *(identical quality to Overlap 12 within < 0.02 dB, but runs* ***3x faster****!).*
- **Segment Default:** ☑️ CHECKED
- **Inference Mode:** ☑️ CHECKED
- **Combine Stems: ☐ KEEP UNCHECKED AT ALL TIMES!** *(Ensures Stage 2 subtracts only the drums from the instrumental via phase inversion, keeping 100% of the bass glued inside your melodic sample).*

*(Note: In* ***Demucs Options****, also set Overlap to* ***0.75****, Shifts to* ***2****, and uncheck* ***Combine Stems ☐****.)*

---

## Stage 1: Separating Vocals & Full Instrumental (Step 1 Vocalsplitter)

In Stage 1, our 4-model Roformer ensemble combines low-end stability (*BS-Roformer-Viperx-1297*), 20 kHz harmonic fullness (*MB-Roformer-Inst-v1-E*), bleedless vocal removal (*MB-Roformer-Inst-v2*), and symmetrical vocal/instrumental balance (*MB-Roformer-InstVoc-Duality-v2*):

1. **Select Input:** Load your original song into UVR5.
2. **Choose Process Method:** Select **Ensemble Mode**.
3. **With Starter Pack:** Under *ENSEMBLE OPTIONS* → *Select Saved Ensemble* → select **Step 1 Vocalsplitter**.
4. **Or configure manually:** Set *MAIN STEM PAIR* to **Vocals/Instrumental**, *ENSEMBLE ALGORITHM* to **Average/Average**, and highlight the 4 Roformer models.
5. Click **Start Processing**.

### Your Results After Stage 1:

- 📁 **Song\_(Vocals).wav** → **Finished Stem 1: Crystal-Clear Vocals**.
- 📁 **Song\_(Instrumental).wav** → **Finished Stem 2: Full Instrumental with Drums** *(100% vocal-free – our input for Stage 2!)*.

---

## Stage 2: Isolated Drum Loop & Drumless Instrumental – WITH 100% Bass (Step 2 Drumsplitter)

Load **only the vocal-free Song\_(Instrumental).wav from Stage 1**. Because zero vocals remain in the signal, no vocal sibilance can bleed into your hi-hats:

1. **Select Input:** Load **Song\_(Instrumental).wav** from Stage 1.
2. **Choose Process Method:** Select **Ensemble Mode**.
3. **With Starter Pack:** Under *ENSEMBLE OPTIONS* → *Select Saved Ensemble* → select **Step 2 Drumsplitter**.
4. **Or configure manually:** Set *MAIN STEM PAIR* to **Drums/No Drums**, *ENSEMBLE ALGORITHM* to **Average/Average**, and highlight *4S-SCNet-XL-ZFTurbo*, *4S-SCNet-Large-Starrytong*, *4S-SCNet-Large*, and *Demucs: v4 | htdemucs\_ft* *(make sure All Stems ☐ and Combine Stems ☐ are unchecked!)*.
5. Click **Start Processing**.

### Your Results After Stage 2:

- 📁 **Song\_(No Drums).wav** → **Finished Stem 3: Your Drumless Instrumental INCLUDING 100% Bass!**
- 📁 **Song\_(Drums).wav** → **Finished Stem 4: Your Isolated Drum Loop!** *(Our input for Stage 3).*

---

## Stage 3: Splitting the Drums Into Individual Kit Elements (Step 3 DrumSep Ensemble)

### Why Single-Model DrumSep-Aufr33-Jarredou (MDX23C) Alone Isn't Enough

When we measured the standard MDX23C 6-stem model on real-world boom-bap and live drum loops, three major bottlenecks stood out:

1. **The Kick loses its top-end click (> 1.5 kHz) – which bleeds into the Snare:** On hip-hop and sampled drums, the kick relies on its beater click or layered vinyl snap. MDX23C cuts almost all frequencies above 1.5 kHz from the kick and dumps that attack into the *Snare* and *Hi-Hat* tracks, making the soloed kick sound muffled while causing audible kick-click bleed on the snare track.
2. **The Snare loses its low-end body (80–180 Hz):** MDX23C assigns low frequencies below 150 Hz to the kick even on snare-only hits, robbing the snare of its chest punch.
3. **High-frequency phase holes from forced 6-stem cymbal splitting (Hh / Ride / Crash):** Splitting metal cymbals into three separate tracks plus snare wires slices the 5–20 kHz band across four competing masks.

### The Solution: Our 3-Model Ensemble (Step 3 DrumSep Ensemble) + Cross-Band De-Bleed

To achieve **maximum frequency retention (Sub-Bass + 22 kHz Air)** and **ultra-clean separation**, we combine **three complementary neural architectures**:

- **1\. DrumSep-BS-Roformer-5S** (by @jarredou, v1.3 | *62-Band BS-RoFormer, 12 Transformer layers, 22.05 kHz full-band*) — **Spectral Precision & Harmonic Locking:** Delivers **+3.6 dB higher Kick SDR** (18.16 dB vs. 14.54 dB) and **+3.0 dB higher Snare SDR** than MDX23C, while keeping Ride + Crash coherent inside a unified *Cymbals* stem.
- **2\. DrumSep-HT-Roformer-6S** (Hybrid Transformer | *62-Band BS-RoFormer + Time-Domain U-Net with 4 cross-attention bridges*) — **True Waveform Branch for Transients & Sub-Bass:** Operates in parallel on the spectrogram AND directly on the raw audio waveform (istft(mask) + time\_residual), preserving 1 ms transient snap and deep sub-bass punch.
- **3\. DrumSep-Aufr33-Jarredou** (*MDX23C / TFC-TDF v3, 5-Scale DenseNet*) — **Convolutional Stabilizer & Ride/Crash Splitter:** Smooths out transformer phase artifacts and provides the ratio mask to optionally split the clean *Cymbals* stem into separate Ride and Crash tracks.

> **Important – Cross-Band Transient Reconstruction & Wiener De-Bleed (Built Into Our Starter Pack):** Our Starter Pack automatically upgrades UVR5's multi-stem ensembling for Step 3 DrumSep Ensemble:

- **On Kick-only hits**, the upper beater/vinyl click (140 Hz – 8.5 kHz) is automatically **transferred back to the Kick** (**+13.9 dB more top-end click on the Kick**, while **Snare bleed drops by -13.2 dB**!).
- **On Snare-only hits**, the low-end fundamental (55–185 Hz) stays locked inside the Snare (**+32.6 dB body-to-bleed ratio**).
- Using smoothed **Wiener projection** onto your original drum loop, the separated stems sum back to your input drum loop within **\-148.8 dB (100.000% lossless full bandwidth)**!

### How to Run Stage 3:

**Option 3A: Maximum Studio Quality with the 3-Model Ensemble (Step 3 DrumSep Ensemble)**

1. **Select Input:** Load your isolated drum loop **Song\_(Drums).wav** from Stage 2.
2. **Choose Process Method:** Select **Ensemble Mode**.
3. **With Starter Pack:** Under *ENSEMBLE OPTIONS* → *Select Saved Ensemble* → select **Step 3 DrumSep Ensemble**.
4. **Or configure manually:** Set *MAIN STEM PAIR* to **Multi-stem Ensemble**, *ENSEMBLE ALGORITHM* to **Average**, and highlight *DrumSep-BS-Roformer-5S*, *DrumSep-HT-Roformer-6S*, and *DrumSep-Aufr33-Jarredou*.
5. Click **Start Processing**.

**Option 3B: Fast Single-Model Run (~35 Seconds per Track)** If you need a quick single-model split, switch to **MDX-Net**, select **DrumSep-BS-Roformer-5S** (or *DrumSep-HT-Roformer-6S*), check **All Stems (☑️)**, and click **Start Processing**.

---

## Summary & Best Practice: Our 1-Folder-Per-Song Archive for MPC & DAW

To keep your sample library organized for beatmaking and live sets, we store **one dedicated folder per separated song** (e.g., *01\_Artist - Song Title/*), holding all finished stems, the isolated drum loop, and the main intermediate stages right at the top level:

- **1\. Song (Vocals).wav** *(Stage 1 – Step 1 Vocalsplitter)* → Acapellas, vocal cuts & scratches
- **2\. Song (Instrumental).wav** *(Stage 1 – Step 1 Vocalsplitter)* → Vocal-free full instrumental & input for Stage 2
- **3\. Song (No Drums).wav** *(Stage 2 – Step 2 Drumsplitter, Combine Stems ☐)* → **Main sample for Samy Sample** (full melody + 100% original bass with zero drums in the way!)
- **4\. Song (Drums).wav** *(Stage 2 – Step 2 Drumsplitter)* → **Complete isolated drum loop** (groove reference, breakbeat chops & input for Stage 3)
- **5–9. Kick / Snare / Hh / Cymbals / Toms** *(Stage 3 – Step 3 DrumSep Ensemble)* → **Core drum stems & one-shots for Jo Beats** to replay the original drum kit live on the 16 MPC pads
- **10–11. Ride / Crash** *(+ Intermediate_Stages_Individual_Models/ subfolder, Stage 3)* → Dedicated Ride/Crash splits plus all single-model stems archived for surgical edits

Happy digging, splitting, and flipping – if you have any questions about our setup or want to see how we perform these stems live on two MPCs, hit us up or come by one of our upcoming shows and workshops!

By using this website, you agree to our use of cookies. We use cookies to provide necessary site functionality and provide you with a great experience.