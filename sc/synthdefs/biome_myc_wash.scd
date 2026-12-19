// MYCELIUM shared bloom wash (0.10.8a1, MY-T3b): a faint common wash under a cluster of three or
// more neighbouring organisms, so a patch sounds like one place. A low hum (the cluster's average
// pitch, folded under about 300 Hz, with a soft fifth and octave) and a soft, wide band of mist
// above it, each swelling on its own slow cycle (20-40 s), drifting slowly across the stereo field.
// `freq`: the hum's pitch; `amp`: its level (the Shared bloom setting and the cluster's energy set it).
// Nothing above about 3 kHz and nothing below 35 Hz. Writes to the private mix bus only; clamped
// and smoothed (pitch glides over 4 s, level over 2 s, pan over 3 s).
SynthDef(\biome_myc_wash, { |out = 0, gate = 1, freq = 110, amp = 0.03, pan = 0,
		attack = 8.0, release = 8.0|
	var f, hum, mist, sig, env;
	f = VarLag.kr(freq.clip(30, 600), 4.0);
	hum = (SinOsc.ar(f, Rand(0, 2pi)) * 0.5)
		+ (SinOsc.ar(f * 1.5 * (1 + (LFNoise2.kr(0.05) * 0.002)), Rand(0, 2pi)) * 0.2)
		+ (SinOsc.ar(f * 2 * (1 + (LFNoise2.kr(0.04) * 0.002)), Rand(0, 2pi)) * 0.15);
	hum = hum * LFNoise2.kr(0.03).range(0.4, 1);
	mist = Resonz.ar(PinkNoise.ar, (f * 3 * (2 ** (LFNoise2.kr(0.03) * 0.3))).clip(60, 2500), 0.2) * 2
		* LFNoise2.kr(0.04).range(0.3, 1);
	sig = LPF.ar(HPF.ar(hum + mist, 35), 3000);
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 2.0),
		(Lag.kr(pan.clip(-1, 1), 3.0) + (LFNoise2.kr(0.05) * 0.15)).clip(-1, 1)));
})
