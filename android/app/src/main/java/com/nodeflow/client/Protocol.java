package com.nodeflow.client;

import android.util.Base64;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;

/** Matches PC receiver framing — see repo docs/protocol.md */
public final class Protocol {

    public static final String TYPE_HELLO = "HELLO";
    public static final String TYPE_OK = "OK";
    public static final String TYPE_REJECT = "REJECT";
    public static final String TYPE_AUDIO = "AUDIO";
    public static final String TYPE_VIDEO = "VIDEO";
    public static final String TYPE_QUALITY = "QUALITY";
    public static final String TYPE_AUDIO_FRAME = "AUDIO_FRAME";
    public static final String TYPE_VIDEO_FRAME = "VIDEO_FRAME";

    public static final byte VERSION = 2;
    public static final int MSG_VIDEO_JPEG = 1;
    public static final int MSG_AUDIO_F32 = 2;
    public static final int MSG_PAIR_REQUEST = 3;
    public static final int MSG_QUALITY_SET = 4;
    public static final int MSG_AUDIO_MUTE = 5;
    public static final int MSG_VIDEO_TOGGLE = 6;

    public static final int MSG_SERVER_ACK = 128;
    public static final int MSG_SERVER_ERROR = 129;
    public static final int MSG_SERVER_SHUTDOWN = 130;
    public static final int MSG_PAIR_ACCEPT = 131;

    private static final byte[] MAGIC = "NF01".getBytes(StandardCharsets.US_ASCII);

    public static final class Message {
        public final String type;
        public final String payload;

        public Message(String type, String payload) {
            this.type = type;
            this.payload = payload;
        }
    }

    private Protocol() {}

    public static String encode(Message message) {
        String type = message == null || message.type == null ? "" : message.type.trim().toUpperCase();
        String payload = message == null || message.payload == null ? "" : message.payload;
        return type + "|" + payload;
    }

    public static Message decode(String rawMessage) {
        if (rawMessage == null) {
            throw new IllegalArgumentException("Message cannot be null");
        }
        String trimmed = rawMessage.trim();
        int separator = trimmed.indexOf('|');
        String type;
        String payload;
        if (separator < 0) {
            type = trimmed;
            payload = "";
        } else {
            type = trimmed.substring(0, separator).trim();
            payload = trimmed.substring(separator + 1);
        }
        if (type.isEmpty()) {
            throw new IllegalArgumentException("Message type cannot be empty");
        }
        return new Message(type.toUpperCase(), payload);
    }

    public static String encodeBinaryPayload(byte[] payload) {
        return Base64.encodeToString(payload == null ? new byte[0] : payload, Base64.NO_WRAP);
    }

    public static String encodeBinaryPayload(byte[] payload, int offset, int length) {
        if (payload == null) {
            return Base64.encodeToString(new byte[0], Base64.NO_WRAP);
        }
        return Base64.encodeToString(payload, offset, length, Base64.NO_WRAP);
    }

    public static byte[] decodeBinaryPayload(String payload) {
        if (payload == null || payload.isEmpty()) {
            return new byte[0];
        }
        return Base64.decode(payload, Base64.NO_WRAP);
    }

    public static byte[] frame(int msgType, int flags, byte[] payload) {
        ByteBuffer bb = ByteBuffer.allocate(12 + payload.length);
        bb.order(ByteOrder.BIG_ENDIAN);
        bb.put(MAGIC);
        bb.put(VERSION);
        bb.put((byte) msgType);
        bb.putShort((short) (flags & 0xffff));
        bb.putInt(payload.length);
        bb.put(payload);
        return bb.array();
    }
}
