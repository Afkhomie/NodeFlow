package com.nodeflow.client;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** PCM16 mono → little-endian bytes for AUDIO_FRAME payloads. */
public final class AudioPcm {

    private AudioPcm() {}

    public static byte[] pcm16MonoToLeBytes(short[] samples, int sampleCount) {
        ByteBuffer bb = ByteBuffer.allocate(sampleCount * 2).order(ByteOrder.LITTLE_ENDIAN);
        for (int i = 0; i < sampleCount; i++) {
            bb.putShort(samples[i]);
        }
        return bb.array();
    }
}
