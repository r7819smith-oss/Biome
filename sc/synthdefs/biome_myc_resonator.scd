// MYCELIUM Resonator organism (milestone SG-E): a short piece of a sound from the
// sample library strikes a set of tuned resonators (Klank, SuperCollider help "Klank":
// specificationsArrayRef, input, freqscale, freqoffset, decayscale), pitched to the
// organism's note like the other species. Each strike plays a short random slice of
// the mono buffer (PlayBuf, loaded whole by the sample bank) through a percussive
// envelope. `rate`: strikes a second (energy and Resonator strikes set it). `bright`
// (0-1): a brighter, longer strike and a longer ring. Five partials, slightly
// inharmonic, like a small bell or bar. Writes to the private mix bus only; clamped,
// band-limited and softly limited, like the other species.
// Its own knobs (0.4.2, Roy's choice; 0-1): `ring`, how long it rings (a quarter to
// four times; 0.5 as before); `metal`, the partials from in tune (0, like a string or
// tube) through the small bar (0.25, as before) to a wide, clanging bell (1), using
// DynKlank (SuperCollider help "DynKlank": Klank whose frequencies may change);
// `damping`, how much faster the upper partials die away and how dark it is (0.5 as
// before).
SynthDef(\biome_myc_resonator, { |out = 0, gate = 1, buf = 0, freq = 220, amp = 0.05,
		bright = 0.5, pan = 0, rate = 0.5, attack = 0.3, release = 4.0,
		ring = 0.5, metal = 0.25, damping = 0.5|
	var f, b, trig, start, strike, exc, sig, env, ringtime, me, da, tuned, bar, bell, ratios, decays;
	f = VarLag.kr(freq.clip(30, 2000), 0.3);
	b = Lag.kr(bright.clip(0, 1), 0.5);
	trig = Dust.kr(Lag.kr(rate.clip(0.05, 8), 0.5));
	start = TRand.kr(0, BufFrames.kr(buf) * 0.9, trig);
	strike = EnvGen.ar(Env.perc(0.002, b.linlin(0, 1, 0.03, 0.12)), trig);
	exc = PlayBuf.ar(1, buf, BufRateScale.kr(buf), trig, start, 0) * strike;
	exc = LPF.ar(exc, b.linexp(0, 1, 900, 9000)) * 0.075;
	ringtime = b.linlin(0, 1, 0.8, 3.0) * Lag.kr(ring.clip(0, 1), 0.3).linexp(0, 1, 0.25, 4);
	me = Lag.kr(metal.clip(0, 1), 1.0);
	da = Lag.kr(damping.clip(0, 1), 0.3);
	tuned = [1, 2, 3, 4, 5];
	bar = [1, 2.01, 3.03, 4.17, 5.43];
	bell = [1, 2.76, 5.40, 8.93, 13.34];
	ratios = bar.collect { |r, i|
		Select.kr(me > 0.25, [(tuned[i] * (1 - (me * 4))) + (r * me * 4),
			(r * (1 - ((me - 0.25) / 0.75))) + (bell[i] * ((me - 0.25) / 0.75))])
	};
	decays = [1, 0.8, 0.6, 0.45, 0.3].collect { |d| d ** (da * 2) };
	sig = DynKlank.ar(`[ratios, [1, 0.5, 0.35, 0.22, 0.15], decays], exc, f, 0, ringtime);
	sig = (LPF.ar(LeakDC.ar(sig), (f * 10 * da.linexp(0, 1, 3, 1/3)).clip(300, 16000)) * 4).tanh * 0.5;
	env = EnvGen.kr(Env.asr(attack.clip(0.05, 30), 1, release.clip(0.1, 10), [2, -3]), gate,
		doneAction: Done.freeSelf);
	Out.ar(out, Pan2.ar(sig * env * Lag.kr(amp.clip(0, 0.25), 0.3), Lag.kr(pan.clip(-1, 1), 1.0)));
})
