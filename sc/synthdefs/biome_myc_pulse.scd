// MYCELIUM Pulse organism (milestone 2D; spec species 7, "pulsing rhythmic
// organisms"): soft, rounded pulses of its note, in time with MYCELIUM's shared clock
// (sixteenth notes on clock_bus). `rate` chooses the gap between pulses (16, 8, 4,
// 2 or 1 sixteenths; energetic organisms pulse more often); `bright` opens the tone and lengthens each
// pulse. Writes to the private mix bus only; clamped and smoothed.
SynthDef(\biome_myc_pulse, { |out = 0, gate = 1, freq = 220, amp = 0.05, bright = 0.5,
		pan = 0, rate = 1, attack = 0.5, release = 4.0, clock_bus = 0|
	var f, b, tick, div, trig, penv, sig, env;
	f = VarLag.kr(freq.clip(30, 2000), 0.3);
	b = Lag.kr(bright.clip(0, 1), 0.5);
	tick = In.kr(clock_bus);
	// rate 0.05-8 picks the gap: 16, 8, 4, 2 or 1 sixteenths (whole note to sixteenth)
	div = Select.kr(rate.clip(0.05, 8).linlin(0.05, 8, 0, 4.99).floor, [16, 8, 4, 2, 1]);
	trig = PulseDivider.kr(tick, div, Rand(0, 15).floor);
	penv = EnvGen.kr(Env.perc(0.008, b.linlin(0, 1, 0.12, 0.6), 1, -5), trig);
	sig = SinOsc.ar(f, 0, 0.7) + (LFTri.ar(f * 2) * 0.25 * b);
	sig = RLPF.ar(sig, (f * b.linexp(0, 1, 2, 10)).clip(60, 12000), 0.6);
	sig = LeakDC.ar(sig) * penv * 1.2;
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 8), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.3), Lag.kr(pan.clip(-1, 1), 1.0)));
})
