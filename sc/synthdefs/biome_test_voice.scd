// BIOME test voice for Stage 0: a sustained, slowly moving filtered tone.
// Every control is range-limited and smoothed so changes never click.
// Writes to a private bus that feeds biome_master, never to the hardware directly.
SynthDef(\biome_test_voice, { |out = 0, gate = 1, freq = 110, cutoff = 1200, rq = 0.5,
		amp = 0.15, mod_rate = 0.1, mod_depth = 0.5, attack = 2.0, release = 3.0|
	var f, cut, sig, env, mod;
	f = VarLag.kr(freq.clip(20, 2000), 0.3);
	mod = SinOsc.kr(Lag.kr(mod_rate.clip(0.01, 10), 0.3)) * Lag.kr(mod_depth.clip(0, 3), 0.3);
	cut = (VarLag.kr(cutoff.clip(40, 12000), 0.3) * (2 ** mod)).clip(40, 16000);
	sig = Saw.ar(f * [1, 1.003]) + (SinOsc.ar(f * 0.5) * 0.5);
	sig = RLPF.ar(sig, cut, Lag.kr(rq.clip(0.05, 1), 0.3));
	env = EnvGen.kr(Env.asr(attack, 1, release), gate, doneAction: Done.freeSelf);
	Out.ar(out, sig * env * Lag.kr(amp.clip(0, 0.5), 0.2) * 0.5);
})
