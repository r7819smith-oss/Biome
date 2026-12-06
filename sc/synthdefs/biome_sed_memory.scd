// SEDIMENT's memory (Stage 3, SD-A; two mono buffers since SD-B). Writes the input bus
// (line in after BIOME's input gain, see biome_input) into two mono buffers, left and
// right, that wrap round, and reports four times a second where it is writing and how
// loud and how bright the last quarter second was, for the Launchpad lights and the
// screen. Makes no sound itself. Mono buffers because GrainBuf, which plays the layers
// (biome_sed_layer), reads mono buffers only (SuperCollider help "GrainBuf": sndbuf).
//   rec: how strongly new sound is written, 0-1 (Memory in), smoothed. At 0 the memory
//        is still written, with silence, so time keeps moving down the grid.
//   resample: 0-0.7 (SD-D): how much of SEDIMENT's own layers (fb_bus, written by
//        biome_sed_layer, which runs earlier in the same block; In gives silence when no
//        layer wrote it) is written back in.
//        While the layers are loud the input is turned down a little, so a speaker
//        playing into a microphone cannot build up; a Limiter (0.9) bounds what is written.
//   src_in, src_other (BG-B): how much of the input and of the other instrument playing
//        (other_bus: its lane, before its level) is written, each 0-1, smoothed. An
//        unused lane bus reads as silence.
//   Reply '/biome/sed': [write position in frames, peak level, brightness 0-1].
// UGens: In, Phasor, BufWr, PeakFollower, HPF, Peak, SendReply (SuperCollider help).
SynthDef(\biome_sed_memory, { |in_bus = 0, bufl = 0, bufr = 0, rec = 1, report_rate = 4, fb_bus = 1000,
		resample = 0, other_bus = 1000, src_in = 1, src_other = 0|
	var sig, fb, duck, frames, phase, level, trig, mono, peak, high, bright;
	sig = (In.ar(in_bus, 2) * Lag.kr(src_in.clip(0, 1), 0.2))
		+ (In.ar(other_bus, 2) * Lag.kr(src_other.clip(0, 1), 0.2));
	level = Lag.kr(rec.clip(0, 1), 0.2);
	fb = In.ar(fb_bus, 2);
	duck = 1 - ((Amplitude.kr((fb[0].abs + fb[1].abs) * 0.5, 0.01, 0.5) * 3 - 0.3).clip(0, 0.6));
	sig = (sig * level * duck) + (fb * Lag.kr(resample.clip(0, 0.7), 0.2));
	sig = Limiter.ar(sig, 0.9, 0.01);
	frames = BufFrames.kr(bufl);
	phase = Phasor.ar(0, BufRateScale.kr(bufl), 0, frames);
	BufWr.ar(sig[0], bufl, phase, 1);
	BufWr.ar(sig[1], bufr, phase, 1);
	mono = (sig[0] + sig[1]) * 0.5;
	trig = Impulse.kr(report_rate.clip(1, 20));
	// The loudest moment since the last report: Peak holds the maximum and is reset one
	// control block after each report (Delay1), so every report covers its own window.
	peak = Peak.kr(A2K.kr(PeakFollower.ar(mono.abs, 0.999)), Delay1.kr(trig));
	high = Peak.kr(A2K.kr(PeakFollower.ar(HPF.ar(mono, 2500).abs, 0.999)), Delay1.kr(trig));
	bright = (high / (peak + 0.0001)).clip(0, 1);
	SendReply.kr(trig, '/biome/sed', [A2K.kr(phase), peak, bright]);
})
