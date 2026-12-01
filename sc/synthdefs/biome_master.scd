// BIOME safety master. Always the last synth before the hardware outputs.
// Chain: NaN/inf removal -> DC blocking -> smoothed master gain and mute
//        -> startup fade-in -> limiter -> final hard clip at the ceiling.
// Also reports output peak levels to the control application.
SynthDef(\biome_master, { |in_bus = 0, out = 0, gain = 0, mute = 0,
		ceiling = 0.891, fade_in = 1.0, meter_rate = 20|
	var sig, level;
	sig = In.ar(in_bus, 2);
	sig = Sanitize.ar(sig);
	sig = LeakDC.ar(sig);
	sig = sig * Lag.kr(gain.clip(0, 1), 0.2);           // master volume, smoothed
	sig = sig * Lag.kr(1 - mute.clip(0, 1), 0.01);      // emergency mute, 10 ms ramp
	sig = sig * Line.kr(0, 1, fade_in);                 // fade in after start
	sig = Limiter.ar(sig, ceiling, 0.01);
	sig = sig.clip2(ceiling);                           // nothing above the ceiling
	level = PeakFollower.ar(sig, 0.999);
	SendReply.kr(Impulse.kr(meter_rate), '/biome/output', A2K.kr(level));
	Out.ar(out, sig);
})
