// ORBITAL's hum (Stage 4, OR-A): one per moving object, for as long as it moves. Two
// slightly detuned sines plus a soft triangle overtone (`tone`, by family), through a
// low-pass filter that BIOME moves with the object's speed and its distance from the
// sun. Every control is smoothed so the 15-a-second updates never step or click.
//   freq: Hz; amp: 0-0.12 (bounded); pan: -1 left to 1 right (the object's position);
//   cutoff: 80-8000 Hz; tone: 0-1; attack, release: seconds (asr envelope, gate).
// UGens: SinOsc, LFTri, LPF, Lag, EnvGen, Pan2 (SuperCollider help).
SynthDef(\biome_orb_hum, { |out = 0, gate = 1, freq = 220, amp = 0.05, pan = 0, cutoff = 1200,
		tone = 0.5, attack = 0.8, release = 2|
	var f, sig, env;
	f = Lag.kr(freq.clip(30, 2000), 0.3);
	sig = (SinOsc.ar(f * [1, 1.003]).sum * 0.5) + (LFTri.ar(f * 2) * Lag.kr(tone.clip(0, 1), 0.3) * 0.25);
	sig = LPF.ar(sig, Lag.kr(cutoff.clip(80, 8000), 0.15));
	env = EnvGen.kr(Env.asr(attack.clip(0.01, 5), 1, release.clip(0.05, 8), [2, -3]), gate, doneAction: 2);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.12), 0.1), Lag.kr(pan.clip(-1, 1), 0.1)));
})
