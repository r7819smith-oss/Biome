// SEDIMENT's memory (Stage 3, SD-A). Writes the input bus (line in after BIOME's input
// gain, see biome_input) into a stereo buffer that wraps round, and reports four times a
// second where it is writing and how loud and how bright the last quarter second was,
// for the Launchpad lights and the screen. Makes no sound itself.
//   rec: how strongly new sound is written, 0-1 (Memory in), smoothed. At 0 the memory
//        is still written, with silence, so time keeps moving down the grid.
//   Reply '/biome/sed': [write position in frames, peak level, brightness 0-1].
// UGens: In, Phasor, BufWr, PeakFollower, HPF, Peak, SendReply (SuperCollider help).
SynthDef(\biome_sed_memory, { |in_bus = 0, buf = 0, rec = 1, report_rate = 4|
	var sig, frames, phase, level, trig, mono, peak, high, bright;
	sig = In.ar(in_bus, 2);
	level = Lag.kr(rec.clip(0, 1), 0.2);
	sig = sig * level;
	frames = BufFrames.kr(buf);
	phase = Phasor.ar(0, BufRateScale.kr(buf), 0, frames);
	BufWr.ar(sig, buf, phase, 1);
	mono = (sig[0] + sig[1]) * 0.5;
	trig = Impulse.kr(report_rate.clip(1, 20));
	// The loudest moment since the last report: Peak holds the maximum and is reset one
	// control block after each report (Delay1), so every report covers its own window.
	peak = Peak.kr(A2K.kr(PeakFollower.ar(mono.abs, 0.999)), Delay1.kr(trig));
	high = Peak.kr(A2K.kr(PeakFollower.ar(HPF.ar(mono, 2500).abs, 0.999)), Delay1.kr(trig));
	bright = (high / (peak + 0.0001)).clip(0, 1);
	SendReply.kr(trig, '/biome/sed', [A2K.kr(phase), peak, bright]);
})
