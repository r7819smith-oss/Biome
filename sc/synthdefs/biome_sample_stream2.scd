// Sample audition and playback streamed from disk (milestone SL-B), 2 channel(s), for
// long recordings that are not loaded whole. `buf` is a cue buffer of a power-of-two
// size (131072 frames), filled by /b_read with "leave file open" (VDiskIn help).
// `rate` is set by BIOME to the file's sample rate over the server's (VDiskIn plays
// at the server's rate otherwise) times the playback speed. Frees itself at the end
// of the file or when the gate closes. Writes to the private mix bus only.
SynthDef(\biome_sample_stream2, { |out = 0, buf = 0, gate = 1, amp = 0.2, rate = 1, pan = 0,
		loop = 0, attack = 0.02, release = 0.3|
	var sig, env;
	sig = VDiskIn.ar(2, buf, rate.clip(0.125, 8), loop.clip(0, 1));
	FreeSelfWhenDone.kr(sig[0]);
	sig = LeakDC.ar(sig);
	env = EnvGen.kr(Env.asr(attack.clip(0.005, 8), 1, release.clip(0.02, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Balance2.ar(sig[0], sig[1], Lag.kr(pan.clip(-1, 1), 0.2)) * env * Lag.kr(amp.clip(0, 0.5), 0.1));
})
