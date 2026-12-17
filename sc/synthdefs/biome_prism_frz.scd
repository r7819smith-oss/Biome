// PRISM, the smooth Freeze of one band (0.10.2a1, Roy's tone direction: warm, slow, no whine).
// A small synth per band that is paused unless the band is frozen (frzClassic 0), so it costs
// nothing the rest of the time. The band's last 1 to 2 seconds are held in a small buffer and
// played back as long overlapping grains, left and right reading different places that drift in
// cycles of about 15 to 25 s, through a soft ceiling near 5 kHz, with the level breathing over
// about 20 s. It fades in and out over frzT seconds. Its sound is added to the band's result bus
// `band_out`; how far it has faded in goes to control bus `frzBus` (0 to 1), which the band's
// own synth (biome_prism_band) uses to fade its own sound out. The synth must not be paused
// until that value has fallen to 0 (the instrument waits for the fade).
// UGens: InFeedback, Phasor, BufWr, Latch, Warp1, LFNoise2, Lag, LPF, Sweep, LocalBuf (SuperCollider help).
// 0.10.2a2: two sizes from one source. biome_prism_frz is the full one (8 overlapping grains, a
// different read for left and right); biome_prism_frzl is the lite one (4 grains, one read for both
// sides) which the instrument uses once four bands are already frozen at once, to keep the Mac
// mini's load down (the same warm sound, less wide). `gentle` shapes the wet share as in the band synth.
(
var make = { |name, overlaps, mono|
	SynthDef(name, { |band_in = 900, band_out = 916, frzBus = 100, opIn = 0, itIn = 0.5,
		frzClassic = 0, frzT = 3, t_reset = 0, gentle = 1, lensAmt = 1|
	var b = InFeedback.ar(band_in, 2);
	var m = (b[0] + b[1]) * 0.5;
	var isFrz = (opIn.round |==| 1);
	var it = Lag.kr(itIn.clip(0, 1), 0.05);
	var age = Sweep.kr(t_reset + Impulse.kr(0), 1);          // seconds since the synth was woken
	// The buffer is written until the freeze takes hold, then the write stops (held) and stays
	// stopped until the freeze has faded out again.
	var tS = isFrz * (it > 0.02) * (age > 1.3) * (1 - frzClassic);
	var wFs = Lag.kr(tS, frzT.clip(0.5, 8));
	var held = ((tS + (wFs > 0.002)) > 0);
	var fn = 98304;                                          // about 2 seconds
	var fb = LocalBuf(fn, 1).clear;
	var fw = Phasor.ar(0, 1 - held, 0, fn);
	var fwr = BufWr.ar(m, fb, fw);
	var fhead = Latch.kr(A2K.kr(fw), held);             // where the write stopped
	var fspan = Latch.kr((age - 0.05).clip(1.0, 2.0), held);        // how much history there is, seconds
	var fref = Latch.kr((Lag.kr(A2K.kr(m.squared), 1.0) / (1 - (age.neg).exp).max(0.3)).sqrt, held);  // the band's average level over the last second or so
	var fread = { |rate|
		var drift = LFNoise2.kr(rate).range(0, 1);
		var dist = 0.9 + ((fspan - 0.9).max(0) * drift);
		var fptr = (fhead - (dist * SampleRate.ir)).wrap(0, fn) / fn;
		var raw = Warp1.ar(1, fb, fptr, 1, 0.8, -1, overlaps, 0.3, 2);
		var got = Lag.kr(A2K.kr(raw.squared), 0.5).sqrt;
		var gs = raw * Lag.kr((fref / (got + 0.0001)).clip(0.3, 6), 0.4);
		var breath = 1 + (0.15 * LFNoise2.kr(0.05));
		LPF.ar(gs, 5000) * breath
	};
	var fz = if(mono) { var one = fread.value(0.045); [one, one] } { [fread.value(0.045), fread.value(0.06)] };
	var wFS = Lag.kr(lensAmt.clip(0, 1), 0.5) * wFs * ((gentle * (it.max(0) ** 1.5)) + ((1 - gentle) * (it * 8).clip(0, 1)));
	Out.kr(frzBus, wFS);
	Out.ar(band_out, Sanitize.ar(fz * wFS));
})
};
[make.value(\biome_prism_frz, 8, false), make.value(\biome_prism_frzl, 4, true)]
)
