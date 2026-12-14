package com.nodeflow.client;

import java.io.IOException;

public final class AppController implements AutoCloseable {

    public enum State {
        IDLE,
        CONNECTING,
        CONNECTED,
        PAIRING,
        PAIRED,
        STREAMING,
        ERROR
    }

    private final StreamTransport transport = new StreamTransport();
    private volatile State state = State.IDLE;

    // Not synchronized: called from the UI thread while the receiver may be
    // blocked in a 5s socket read — locking here caused ANRs.
    public State getState() {
        return state;
    }

    public boolean isConnected() {
        return transport.isConnected();
    }

    public synchronized StreamTransport.ServerMessage connectAndPair(String host, int port, String code) throws IOException {
        if (state == State.ERROR) {
            reset();
        }
        ensureState(State.IDLE);
        setState(State.CONNECTING);
        try {
            transport.connect(host, port);
            setState(State.CONNECTED);
            setState(State.PAIRING);
            transport.sendMessage(new Protocol.Message(Protocol.TYPE_HELLO, code == null ? "" : code.trim().toUpperCase()));
            StreamTransport.ServerMessage response = transport.receiveMessage();
            if (response.type == StreamTransport.MSG_OK) {
                setState(State.PAIRED);
                return response;
            }
            setState(State.ERROR);
            throw new IOException("Handshake rejected by server");
        } catch (IOException e) {
            setState(State.ERROR);
            throw e;
        }
    }

    public synchronized void disconnect() {
        reset();
    }

    public synchronized void reset() {
        transport.close();
        setState(State.IDLE);
    }

    public synchronized void stopStreamingMode() {
        if (state == State.STREAMING) {
            setState(State.PAIRED);
        }
    }

    public synchronized void sendAudioToggle(boolean enabled) {
        onMessage(new Protocol.Message(Protocol.TYPE_AUDIO, enabled ? "START" : "STOP"));
    }

    public synchronized void sendVideoToggle(boolean enabled) {
        onMessage(new Protocol.Message(Protocol.TYPE_VIDEO, enabled ? "START" : "STOP"));
    }

    public synchronized void setQuality(String level) {
        onMessage(new Protocol.Message(Protocol.TYPE_QUALITY, level == null ? "" : level.trim().toUpperCase()));
    }

    public synchronized void sendVideoFrame(byte[] jpeg) {
        onMessage(new Protocol.Message(Protocol.TYPE_VIDEO_FRAME, Protocol.encodeBinaryPayload(jpeg)));
    }

    // Not synchronized: this blocks in readLine() for seconds; holding the
    // controller monitor would freeze getState()/senders on other threads.
    public StreamTransport.ServerMessage receiveMessage() throws IOException {
        requireAtLeast(State.CONNECTED, State.PAIRING, State.PAIRED, State.STREAMING);
        return transport.receiveMessage();
    }

    public synchronized void onMessage(Protocol.Message message) {
        requireReadyForStreaming();
        markStreamingIfNeeded();
        transport.sendMessage(message);
    }

    @Override
    public synchronized void close() {
        reset();
    }

    private void setState(State nextState) {
        state = nextState;
    }

    private void ensureState(State... allowedStates) {
        for (State allowedState : allowedStates) {
            if (state == allowedState) {
                return;
            }
        }
        throw new IllegalStateException("Invalid controller state: " + state);
    }

    private void requireReadyForStreaming() {
        requireAtLeast(State.PAIRED, State.STREAMING);
    }

    private void markStreamingIfNeeded() {
        if (state == State.PAIRED) {
            setState(State.STREAMING);
        }
    }

    private void requireAtLeast(State... allowedStates) {
        for (State allowedState : allowedStates) {
            if (state == allowedState) {
                return;
            }
        }
        throw new IllegalStateException("Action not allowed in state: " + state);
    }
}