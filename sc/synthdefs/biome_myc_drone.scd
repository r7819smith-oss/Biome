// MYCELIUM Drone organism (milestone 2B): soft sine and additive tones that change
// slowly. `bright` (0-1, from the organism's energy) adds upper partials; a slow
// random drift makes each organism breathe. Writes to the private mix bus only.
// Every control is clamped and smoothed so changes never click.
SynthDef(\biome_myc_drone, { |out = 0, gate = 1, freq = 110, amp = 0.05, bright = 0.5,
		pan = 0, rate = 0.5, attack = 2.0, release = 4.0|
	var f, b, partials, sig, env, drift;
	f = VarLag.kr(freq.clip(30, 2000), 1.5);
	b = Lag.kr(bright.clip(0, 1), 1.0);
	drift = LFNoise2.kr(Lag.kr(rate.clip(0.05, 8), 1) * 0.2);
	partials = [1, 2, 3, 4, 5];
	sig = Mix.fill(partials.size, { |i|
		var n = partials[i];
		SinOsc.ar(f * n * (1 + (drift * 0.002 * n)), Rand(0, 2pi)) * (b ** i) / n
	});
	sig = sig + (SinOsc.ar(f * 1.003) * 0.3);           // gentle beating
	sig = sig * (0.8 + (drift * 0.2)) * 0.5;
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 8), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.5), Lag.kr(pan.clip(-1, 1), 1.0)));
})
