// Recording to disk (milestone SL-D), two channels. Reads the stereo bus `in_bus`
// (BIOME's input bus: line in after the input gain) and writes it to buffer `buf`,
// which /b_write has opened with "leave file open" (DiskOut help). Makes no sound:
// it writes to no output bus. Stopped by /n_free; the file is then closed with
// /b_close, which writes its header.
SynthDef(\biome_record2, { |in_bus = 0, buf = 0|
	DiskOut.ar(buf, In.ar(in_bus, 2));
})
