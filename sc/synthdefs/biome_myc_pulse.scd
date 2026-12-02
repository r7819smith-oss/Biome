// MYCELIUM Pulse organism (milestones 2D and 2D follow-up; spec species 7, "pulsing
// rhythmic organisms"): soft, rounded pulses of its note.
// - chaos 0: locked in time with MYCELIUM's shared clock (sixteenths on clock_bus);
//   `rate` chooses the gap (16, 8, 4, 2 or 1 sixteenths; energetic organisms pulse
//   more often).
// - chaos above 0 (Roy, 2D): the Pulse bounces like a dropped ball, a few pulses with
//   shrinking gaps, then a pause, and again. More chaos: faster-shrinking gaps, more
//   bounces, longer and more varied pauses, and irregular timing. Shorter gaps sound
//   softer, as with a ball losing energy. The basic gap still follows tempo and `rate`.
// `bright` opens the tone and lengthens each pulse. Writes to the private mix bus only;
// clamped and smoothed.
SynthDef(\biome_myc_pulse, { |out = 0, gate = 1, freq = 220, amp = 0.05, bright = 0.5,
		pan = 0, rate = 1, attack = 0.5, release = 4.0, clock_bus = 0, tempo = 72, chaos = 0|
	var f, b, c, tick, div, locked, gap, grow, dur, bounced, free, trig, level, penv, sig, env;
	f = VarLag.kr(freq.clip(30, 2000), 0.3);
	b = Lag.kr(bright.clip(0, 1), 0.5);
	c = Lag.kr(chaos.clip(0, 1), 0.5);
	tick = In.kr(clock_bus);
	// rate 0.05-8 picks the gap: 16, 8, 4, 2 or 1 sixteenths (whole note to sixteenth)
	div = Select.kr(rate.clip(0.05, 8).linlin(0.05, 8, 0, 4.99).floor, [16, 8, 4, 2, 1]);
	locked = PulseDivider.kr(tick, div, Rand(0, 15).floor);
	gap = 60 / tempo.clip(30, 200) * div / 4;                 // seconds, as when locked
	grow = c.linlin(0, 1, 0.9, 0.55);                         // how fast the gaps shrink
	dur = Dseq([
		Dgeom(gap * Dwhite(0.7, 1.3), grow, Diwhite(2, 3 + (c * 6), 1)),
		gap * Dwhite(0.5 + c, 1.5 + (c * 5))                    // the pause before the next drop
	], inf) * Dwhite(1 - (c * 0.3), 1 + (c * 0.3));
	bounced = TDuty.kr(dur.max(0.04), 0, 1);
	free = c > 0.03;
	trig = Select.kr(free, [locked, bounced]);
	level = Select.kr(free, [1, (Timer.kr(trig) / gap).clip(0.25, 1).sqrt]);
	penv = EnvGen.kr(Env.perc(0.008, b.linlin(0, 1, 0.12, 0.6), 1, -5), trig,
		Latch.kr(level, trig));
	sig = SinOsc.ar(f, 0, 0.7) + (LFTri.ar(f * 2) * 0.25 * b);
	sig = RLPF.ar(sig, (f * b.linexp(0, 1, 2, 10)).clip(60, 12000), 0.6);
	sig = LeakDC.ar(sig) * penv * 1.2;
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 8), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.3), Lag.kr(pan.clip(-1, 1), 1.0)));
})
