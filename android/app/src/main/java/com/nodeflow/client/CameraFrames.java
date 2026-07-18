package com.nodeflow.client;

import android.graphics.Bitmap;

import androidx.camera.core.ImageProxy;

import java.io.ByteArrayOutputStream;

/** RGBA ImageAnalysis → JPEG (baseline). */
public final class CameraFrames {

    private CameraFrames() {}

    public static byte[] toJpeg(ImageProxy image, int quality) {
        Bitmap bmp = toBitmap(image);
        if (bmp == null) {
            return new byte[0];
        }
        ByteArrayOutputStream baos = new ByteArrayOutputStream();
        try {
            bmp.compress(Bitmap.CompressFormat.JPEG, quality, baos);
            return baos.toByteArray();
        } finally {
            bmp.recycle();
        }
    }

    private static Bitmap toBitmap(ImageProxy image) {
        if (image.getPlanes().length < 1) {
            return null;
        }
        ImageProxy.PlaneProxy plane = image.getPlanes()[0];
        java.nio.ByteBuffer buffer = plane.getBuffer();
        int w = image.getWidth();
        int h = image.getHeight();
        int rowStride = plane.getRowStride();
        int pixelStride = plane.getPixelStride();

        Bitmap bitmap = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        buffer.rewind();

        if (pixelStride == 4 && rowStride == w * 4) {
            bitmap.copyPixelsFromBuffer(buffer);
            return bitmap;
        }

        int[] pixels = new int[w * h];
        for (int y = 0; y < h; y++) {
            int rowStart = y * rowStride;
            for (int x = 0; x < w; x++) {
                int i = rowStart + x * pixelStride;
                if (i + 3 >= buffer.capacity()) {
                    bitmap.recycle();
                    return null;
                }
                int r = buffer.get(i) & 0xff;
                int g = buffer.get(i + 1) & 0xff;
                int b = buffer.get(i + 2) & 0xff;
                int a = buffer.get(i + 3) & 0xff;
                pixels[y * w + x] = (a << 24) | (r << 16) | (g << 8) | b;
            }
        }
        bitmap.setPixels(pixels, 0, w, 0, 0, w, h);
        return bitmap;
    }
}
