// BIOME input stage (Stage 1, milestone 1D). Replaces biome_input_meter.
// Chain for hardware inputs 1-2: NaN/inf removal -> DC blocking -> smoothed input gain,
// then
//   (a) the input bus, where instruments that listen will read it (from Stage 3);
//   (b) the input meter reported to BIOME (after the gain, so it shows what BIOME gets);
//   (c) dry monitoring into the mix bus, off by default, smoothed, and through the
//       master safety chain like every other sound (limiter, ceiling).
// gain is an amplitude (0 to 16, i.e. up to +24 dB); dry is an amplitude (0 to 1).
SynthDef(\biome_input, { |gain = 1, dry = 0, input_bus = 0, mix_bus = 0, meter_rate = 20|
	var sig, level;
	sig = SoundIn.ar([0, 1]);
	sig = Sanitize.ar(sig);
	sig = LeakDC.ar(sig);
	sig = sig * Lag.kr(gain.clip(0, 16), 0.1);
	level = PeakFollower.ar(sig, 0.999);
	SendReply.kr(Impulse.kr(meter_rate), '/biome/input', A2K.kr(level));
	Out.ar(input_bus, sig);
	Out.ar(mix_bus, sig * Lag.kr(dry.clip(0, 1), 0.1));
})
