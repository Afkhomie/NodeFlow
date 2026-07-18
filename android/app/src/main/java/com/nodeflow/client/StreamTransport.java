package com.nodeflow.client;

import android.util.Log;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.charset.StandardCharsets;

/**
 * Plain TCP client for Phase 1 LAN pairing.
 */
public final class StreamTransport implements AutoCloseable {

    public static final int MSG_OK = 1;
    public static final int MSG_REJECT = 2;
    private static final int CONNECT_TIMEOUT_MS = 5000;
    private static final int RESPONSE_TIMEOUT_MS = 5000;

    private static final String TAG = "NodeFlow";

    private Socket socket;
    private BufferedOutputStream out;
    private BufferedInputStream in;

    public synchronized void connect(String host, int port) throws IOException {
        closeQuietly();
        Socket plain = new Socket();
        plain.connect(new InetSocketAddress(host, port), CONNECT_TIMEOUT_MS);
        plain.setSoTimeout(RESPONSE_TIMEOUT_MS);
        this.socket = plain;
        this.out = new BufferedOutputStream(plain.getOutputStream(), 1024);
        this.in = new BufferedInputStream(plain.getInputStream());
        Log.i(TAG, "TCP connected to " + host + ":" + port);
    }

    public synchronized boolean isConnected() {
        return socket != null && socket.isConnected() && !socket.isClosed();
    }

    public synchronized void sendVideoJpeg(byte[] jpeg) {
        sendMessage(new Protocol.Message(Protocol.TYPE_VIDEO_FRAME, Protocol.encodeBinaryPayload(jpeg)));
    }

    public synchronized void sendAudioFramePcm16(byte[] pcm16LePayload) {
        sendMessage(new Protocol.Message(Protocol.TYPE_AUDIO_FRAME, Protocol.encodeBinaryPayload(pcm16LePayload)));
    }

    public synchronized void sendAudioToggle(boolean enabled) {
        sendMessage(new Protocol.Message(Protocol.TYPE_AUDIO, enabled ? "START" : "STOP"));
    }

    public synchronized void sendPairRequest(String code) throws IOException {
        sendHello(code);
    }

    public synchronized void sendHello(String code) throws IOException {
        if (!isConnected()) return;
        sendMessage(new Protocol.Message(Protocol.TYPE_HELLO, code == null ? "" : code.trim().toUpperCase()));
    }

    public synchronized void sendQualitySet(String quality) {
        String value = quality == null ? "" : quality.trim().toUpperCase();
        sendMessage(new Protocol.Message(Protocol.TYPE_QUALITY, value));
    }

    public synchronized void sendAudioMute(boolean muted) {
        sendAudioToggle(!muted);
    }

    public synchronized void sendVideoToggle(boolean on) {
        sendMessage(new Protocol.Message(Protocol.TYPE_VIDEO, on ? "START" : "STOP"));
    }

    /** Blocking read of next plain-text server line. */
    public ServerMessage receiveMessage() throws IOException {
        String line = readLine();
        Protocol.Message message = Protocol.decode(line);
        int type;
        if (Protocol.TYPE_OK.equals(message.type)) {
            type = MSG_OK;
        } else if (Protocol.TYPE_REJECT.equals(message.type)) {
            type = MSG_REJECT;
        } else {
            throw new IOException("Unexpected server response: " + message.type);
        }
        Log.i(TAG, "TCP <- " + Protocol.encode(message));
        return new ServerMessage(type, 0, line.getBytes(StandardCharsets.UTF_8));
    }

    public String readLine() throws IOException {
        if (!isConnected()) {
            throw new IOException("Socket not connected");
        }
        StringBuilder builder = new StringBuilder();
        while (true) {
            int value = in.read();
            if (value == -1) {
                break;
            }
            if (value == '\n') {
                break;
            }
            if (value != '\r') {
                builder.append((char) value);
            }
            if (builder.length() > 128) {
                throw new IOException("Server line too long");
            }
        }
        String line = builder.toString().trim();
        if (line.isEmpty()) {
            throw new IOException("Server closed connection without a response");
        }
        return line;
    }

    public synchronized void sendMessage(Protocol.Message message) {
        if (!isConnected()) {
            return;
        }
        String line = Protocol.encode(message) + "\n";
        try {
            out.write(line.getBytes(StandardCharsets.UTF_8));
            out.flush();
            Log.i(TAG, "TCP -> " + line.trim());
        } catch (IOException e) {
            Log.e(TAG, "TCP send failed", e);
            closeQuietly();
        }
    }

    public static class ServerMessage {
        public final int type;
        public final int flags;
        public final byte[] payload;

        public ServerMessage(int type, int flags, byte[] payload) {
            this.type = type;
            this.flags = flags;
            this.payload = payload;
        }
    }

    @Override
    public synchronized void close() {
        closeQuietly();
    }

    private void closeQuietly() {
        OutputStream o = out;
        out = null;
        InputStream i = in;
        in = null;
        Socket s = socket;
        socket = null;
        try { if (o != null) o.close(); } catch (IOException ignored) {}
        try { if (i != null) i.close(); } catch (IOException ignored) {}
        try {
            if (s != null) {
                s.close();
                Log.i(TAG, "TCP connection closed");
            }
        } catch (IOException ignored) {}
    }
}
