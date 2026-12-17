// PRISM, one band's operations (0.10.1a3). Roy's heavy scene (PRISM, RESONANCE, MYCELIUM and
// ORBITAL) crackled: PRISM ran every operation's chain on all eight bands all the time (about
// 18% of the Mac mini). The chains now live here, one synth per band, which the instrument
// pauses (/n_run 0) while its band is on Original, so an idle band costs nothing. The
// main synth biome_prism splits the source, writes each band's stereo signal to `band_in` and
// reads this synth's result from `band_out` (both through InFeedback, so the order of the
// nodes does not matter), and shares its beat on control bus `beat_bus`.
//   opIn 0-7: Original, Freeze, Stretch, Pitch shift, Smear, Pulse, Scatter, Regenerate;
//   itIn 0-1 the amount, mvIn 0-1 the movement; band 0-7 (Pulse's gates cascade by band).
// 0.10.2a2 (PRISM-G2): `gentle` 1 is the softer way an operation is mixed in: the wet share follows the
// knob as it^1.5 (so the lower half is a little of the effect, not nearly all of it), the dry sound
// is what is left, and each share glides over `blendT` seconds (0.5 to 8) so an operation fades in
// and out; `gentle` 0 is the old mix (full wet from 12% of the knob, 0.1 s glide).
// The processing is the one 0.10.0's biome_prism ran, unchanged, except Freeze (0.10.2a1): with
// frzClassic 1 it is the old one (held FFT frame, phases scrambled); otherwise the smooth Freeze
// is made by biome_prism_frz, a separate synth that only runs while the band is frozen (it costs
// nothing otherwise) and tells this one how far it has faded in on control bus `frzBus`; this
// synth takes that share off the band's own sound.
// UGens: InFeedback, In, LocalIn, LocalOut, LocalBuf, BufWr, Warp1, FFT, IFFT, PV_MagFreeze,
// PV_Diffuser, PV_MagSmear, DelayC, LeakDC, Sanitize, LagUD (SuperCollider help).
SynthDef(\biome_prism_band, { |band_in = 900, band_out = 916, beat_bus = 90, band = 0,
		opIn = 0, itIn = 0.5, mvIn = 0.5, t_reset = 0, frzClassic = 0, frzBus = 100, gentle = 1, blendT = 2, lensAmt = 1|
	var result;
	var b = InFeedback.ar(band_in, 2);
		var m = (b[0] + b[1]) * 0.5;
		var op = opIn.round.clip(0, 7);
		var it = Lag.kr(itIn.clip(0, 1), 0.05);
		var mv = Lag.kr(mvIn.clip(0, 1), 0.05);
		var isFrz = (op |==| 1), isStr = (op |==| 2), isPch = (op |==| 3);
		var isSme = (op |==| 4), isPul = (op |==| 5), isSca = (op |==| 6), isReg = (op |==| 7);
		// 0.10.1a3: this synth sleeps while its band is on Original, so its ring buffer holds
		// only what was written since it woke (`t_reset` says when). `age` is the seconds since
		// then, and every read stays inside that history instead of reading stale or empty
		// frames: the reader follows 0.35 s behind (Stretch: and falls further behind) but never
		// further than the sound it has heard, so a band woken for Stretch does not play silence.
		var age = Sweep.kr(t_reset + Impulse.kr(0), 1);
		var n = 262144;                                     // frames of the ring buffer
		var lb = LocalBuf(n, 1).clear;
		var wp = Phasor.ar(0, 1, 0, n);
		var wr = BufWr.ar(m, lb, wp);
		// Stretch: the reader follows the writer more slowly (1 down to a sixteenth); how far
		// it has fallen behind grows until three seconds, then it starts again near live.
		// Pitch shift: the grains are read faster or slower (it 0.5 is no shift, 1 is an octave up).
		var r = 1 + (isStr * ((1 / (1 + (it * 15))) - 1));
		var fs = 2 ** (isPch * ((it - 0.5) * 2));
		var reset = ((HPZ1.kr(op).abs > 0) + (t_reset > 0)) > 0;
		var lag = Phasor.ar(K2A.ar(reset), (1 - r) / SampleRate.ir, 0, 3.0);
		var ptr = (wp - (((0.35 + lag).clip(0.15, (age - 0.05).max(0.15))) * SampleRate.ir)).wrap(0, n) / n;
		var raw = Warp1.ar(1, lb, ptr, fs, 0.1, -1, 4, 0.1, 2);
		// Warp1's level depends on how alike its overlapping grains are (a steady tone adds up,
		// noise does not), so it is brought to the level of the sound it is reading, measured (RMS)
		// from the ring buffer at the same place (limited to a quarter and eight times).
		var ref = Lag.kr(A2K.kr(BufRd.ar(1, lb, ptr * n, 0, 1).squared), 0.2).sqrt;
		var got = Lag.kr(A2K.kr(raw.squared), 0.2).sqrt;
		var g = raw * Lag.kr((ref / (got + 0.0001)).clip(0.25, 8), 0.1);
		// Scatter: short grains read from anywhere in the last two seconds, each with its own
		// pitch (as far as `mv` allows, up to a fifth either way); the left and the right are two
		// separate readers, so the grains land at different places in the stereo picture.
		var scat = { |seed|
			var jit = LFNoise0.ar(50);
			var sptr = (wp - ((0.4 + ((jit * 0.5 + 0.5) * 1.6 * it)) * (age * 0.5).clip(0, 1) * SampleRate.ir)).wrap(0, n) / n;
			var sfs = 2 ** (LFNoise0.kr(50) * mv * (7 / 12));
			var sraw = Warp1.ar(1, lb, sptr, sfs, 0.06, -1, 4, 0.3, 2);
			var sref = Lag.kr(A2K.kr(BufRd.ar(1, lb, sptr * n, 0, 1).squared), 0.2).sqrt;
			var sgot = Lag.kr(A2K.kr(sraw.squared), 0.2).sqrt;
			sraw * Lag.kr((sref / (sgot + 0.0001)).clip(0.25, 8), 0.1)
		};
		var sc = [scat.value(1), scat.value(2)];
		// Freeze: an FFT whose magnitudes are held, with the phases re-scrambled each frame so
		// the held sound is a steady tone, not a stutter.
		var ch = FFT(LocalBuf(2048), m, 0.5, 1);
		var ch2 = PV_MagFreeze(ch, isFrz * (it > 0.02) * (age > 0.15));
		var ch3 = PV_Diffuser(ch2, Impulse.kr(35));
		var f = IFFT(ch3, 1);
		// Smear: the magnitudes are blurred across neighbouring bins (up to 48), phases kept.
		var sch = FFT(LocalBuf(2048), m, 0.5, 1);
		var sch2 = PV_MagSmear(sch, (it * 48).clip(0, 48));
		var sme0 = IFFT(sch2, 1);
		// blurring the magnitudes loses level (most for a steady tone), so it is brought back to
		// the band's own level (measured RMS, limited to a quarter and twenty times)
		var sme = sme0 * Lag.kr((Lag.kr(A2K.kr(m.squared), 0.3).sqrt / (Lag.kr(A2K.kr(sme0.squared), 0.3).sqrt + 0.0001)).clip(0.25, 20), 0.2);
		// Pulse: the band is gated in time with the tempo; `mv` picks 1, 2, 3, 4, 6 or 8 pulses
		// a beat, each band a little later than the one below so the gates cascade; `it` is depth.
		var steps = Select.kr((mv * 5.999).floor, [1, 2, 3, 4, 6, 8]);
		var x = (In.kr(beat_bus) * steps) + (band / 8);
		var open = (x - x.floor) < 0.5;
		var gate = LagUD.ar(K2A.ar(open), 0.003, 0.012);
		var la = Lag.kr(lensAmt.clip(0, 1), 0.5);      // 0.10.2a3 Lens amount: scales every operation
		var pulse = 1 - (isPul * it * la * (1 - gate));
		// Regenerate: the band feeds back through a delay (`mv`: 20 ms to 600 ms); `it` is how
		// much comes back (up to 0.9, softly clipped, made up so a steady tone is not louder).
		var fbk = Lag.kr(isReg * it * la * 0.9, 0.1);
		var fbIn = LocalIn.ar(2);
		var y = b + (fbIn * fbk);
		var dt = (0.02 * (30 ** mv)) - 0.0015;
		var yc = (y * (1 - (fbk * fbk)).sqrt).tanh;
		var curve = { |x| (gentle * (x.max(0) ** 1.5)) + ((1 - gentle) * (x * 8).clip(0, 1)) };
		var pcurve = { |x| (gentle * ((x.abs * 2).clip(0, 1) ** 1.5)) + ((1 - gentle) * (x.abs * 16).clip(0, 1)) };
		var lagT = (gentle * blendT.clip(0.5, 8)) + ((1 - gentle) * 0.1);
		var wF = Lag.kr(isFrz * curve.value(it) * frzClassic, lagT) * la;
		var wFS = In.kr(frzBus).clip(0, 1);
		var wG = Lag.kr((isStr * curve.value(it)) + (isPch * pcurve.value(it - 0.5)), lagT) * la;
		var wS = Lag.kr(isSme * curve.value(it), lagT) * la;
		var wC = Lag.kr(isSca * curve.value(it), lagT) * la;
	LocalOut.ar(LeakDC.ar(DelayC.ar(y, 0.7, dt.max(0.0)).tanh));
	result = (yc * pulse * (1 - wF - wFS - wG - wS - wC).max(0))
			+ ((((f * 2.2) * wF) + (g * wG) + (sme * wS)) ! 2) + (sc * wC);
	Out.ar(band_out, Sanitize.ar(result));
})
