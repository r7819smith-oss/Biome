// ORBITAL note from the sample library (Stage 4, OR-D): a family whose Sound is set to
// Sample plays its chosen sound as a struck note. Mono buffer `buf` (loaded whole by the
// sample bank), played once at `rate` (its pitch: 1 = as recorded), shaped by a struck
// envelope and a low-pass that opens with `bright`. One-shot: frees itself when the
// envelope or the sound ends.
//   buf: buffer; rate: 0.25-4; amp: 0-0.25 (bounded); pan: -1 to 1; bright: 0-1;
//   decay: seconds (0.05-8).
// UGens: PlayBuf, BufRateScale, EnvGen, Env.perc, LPF, LeakDC, Pan2 (SuperCollider help).
SynthDef(\biome_orb_sample, { |out = 0, buf = 100, rate = 1, amp = 0.05, pan = 0, bright = 0.5, decay = 2|
	var d, b, sig, env;
	d = decay.clip(0.05, 8);
	b = bright.clip(0, 1);
	sig = PlayBuf.ar(1, buf, BufRateScale.kr(buf) * rate.clip(0.25, 4), doneAction: Done.freeSelf);
	env = EnvGen.kr(Env.perc(0.003, d, 1, -4), doneAction: Done.freeSelf);
	sig = LPF.ar(LeakDC.ar(sig), b.linexp(0, 1, 600, 16000));
	Out.ar(out, Pan2.ar(sig * env * amp.clip(0, 0.25), pan.clip(-1, 1)));
})
