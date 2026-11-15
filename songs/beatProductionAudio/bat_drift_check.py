import librosa, numpy as np, sys
B=sys.argv[1]
pairs={"habstrack":("baseSongs/habstrack_clowns/habstrack_clownsModifiedLow.mp3","habstrackBeats"),
"honeysuckle":("baseSongs/honeySuckle/honeysuckleRoseModifiedLow.mp3","honeysuckleBeats"),
"lettuce":("baseSongs/lettuce/lettuceModifiedLow.mp3","lettuceBeats"),
"floorplan":("baseSongs/floorplanNoLie/floorplanNoLieModifiedLow.mp3","floorplanBeats"),
"softSand":("baseSongs/softSand/softSandModifiedLow.mp3","softSandBeats"),
"eclectic":("baseSongs/eclecticElectric/eclecticElectricModifiedLow.mp3","eclecticBeats"),
"training":("baseSongs/training/trainingBaseModified.mp3","training")}
for n,(s,c) in pairs.items():
    y,sr=librosa.load(f"{B}/{s}",sr=22050)
    z,_=librosa.load(f"{B}/{c}/downmetronome_0.mp3",sr=22050)
    clicks=librosa.onset.onset_detect(y=z,sr=sr,units="time",backtrack=False)
    clicks=clicks[np.r_[True,np.diff(clicks)>0.2]]
    ibi=np.median(np.diff(clicks))
    # song onset envelope phase vs click grid, in 15 s windows
    env=librosa.onset.onset_strength(y=y,sr=sr,hop_length=64); t=librosa.times_like(env,sr=sr,hop_length=64)
    out=[]
    for w0 in np.arange(0,clicks[-1]-10,15):
        cs=clicks[(clicks>=w0)&(clicks<w0+15)]
        lags=np.linspace(-0.5,0.5,81)*ibi
        prof=[np.mean(np.interp(cs+l,t,env)) for l in lags]
        out.append(lags[int(np.argmax(prof))]/ibi*8)
    print(f"{n:12s} bpm={60/ibi:6.1f} song-onset peak rel. to click, in 1/8 beats per 15s window:",np.round(out,2))
