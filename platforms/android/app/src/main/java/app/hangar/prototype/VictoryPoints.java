package app.hangar.prototype;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.DashPathEffect;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.Gravity;
import android.widget.TextView;

/** Keep native TextView measurement, accessibility and scoring actions. */
final class VictoryPoints extends TextView {
    // Same 6 by 10 stroke cells as companion/vp_display.py. Last cell is minus.
    private static final Path[] GLYPHS = {
        path(1.5f, .6f, 4.5f, .6f, 5.4f, 1.5f, 5.4f, 8.5f, 4.5f, 9.4f, 1.5f, 9.4f, .6f, 8.5f,
                .6f, 1.5f, 1.5f, .6f, 2, .6f),
        path(1.2f, 2.4f, 3.1f, .6f, 3.5f, .6f, 3.5f, 10),
        path(.6f, 2.3f, .6f, 1.4f, 1.4f, .6f, 4.6f, .6f, 5.4f, 1.4f, 5.4f, 4, .6f, 7.6f,
                .6f, 9.4f, 6, 9.4f),
        path(0, .6f, 4.5f, .6f, 5.4f, 1.5f, 5.4f, 4, 4.4f, 5, 1.9f, 5, 4.4f, 5,
                5.4f, 6, 5.4f, 8.5f, 4.5f, 9.4f, 0, 9.4f),
        path(.6f, 0, .6f, 5.7f, 5, 5.7f, 5, 0, 5, 10),
        path(6, .6f, .6f, .6f, .6f, 4.6f, 4.5f, 4.6f, 5.4f, 5.5f, 5.4f, 8.5f, 4.5f, 9.4f,
                1.5f, 9.4f, .6f, 8.5f, .6f, 7.8f),
        path(5.4f, 1.9f, 4.1f, .6f, 1.6f, .6f, .6f, 1.6f, .6f, 8.5f, 1.5f, 9.4f, 4.5f, 9.4f,
                5.4f, 8.5f, 5.4f, 5.5f, 4.5f, 4.6f, .6f, 4.6f),
        path(0, .6f, 5.4f, .6f, 5.4f, 1.2f, 1.5f, 9.8f),
        path(1.5f, 5, .6f, 4.1f, .6f, 1.5f, 1.5f, .6f, 4.5f, .6f, 5.4f, 1.5f, 5.4f, 4.1f,
                4.5f, 5, 1.5f, 5, .6f, 5.9f, .6f, 8.5f, 1.5f, 9.4f, 4.5f, 9.4f, 5.4f, 8.5f,
                5.4f, 5.9f, 4.5f, 5),
        path(.8f, 8.5f, 1.7f, 9.4f, 4.4f, 9.4f, 5.4f, 8.4f, 5.4f, 1.5f, 4.5f, .6f, 1.5f, .6f,
                .6f, 1.5f, .6f, 4.5f, 1.5f, 5.4f, 5.4f, 5.4f),
        path(.5f, 5, 5.5f, 5)
    };
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final DashPathEffect mesh = new DashPathEffect(new float[]{.85f, .15f}, 0);

    private static Path path(float... points) {
        Path p = new Path();
        p.moveTo(points[0], points[1]);
        for (int i = 2; i < points.length; i += 2) p.lineTo(points[i], points[i + 1]);
        return p;
    }

    VictoryPoints(Context context) {
        super(context);
        setText("00");
        setTextSize(34);
        setTypeface(ConsoleSkin.digits(context));
        setGravity(Gravity.CENTER);
        setMaxLines(1);
        setWidth(ConsoleSkin.dp(context, 56));
        setMinimumHeight(ConsoleSkin.dp(context, 50));
        // Only these two small surfaces need stroke shadows on older Android.
        setLayerType(LAYER_TYPE_SOFTWARE, null);
    }

    private void recess(Canvas canvas, float x, float top, int color) {
        paint.setColor(color);
        float r = 13 - x;
        canvas.drawRoundRect(x, top, 80 - x, 72 - x, r, r, paint);
    }

    @Override protected void onDraw(Canvas canvas) {
        float scale = Math.min(getWidth() / 80f, getHeight() / 72f);
        canvas.save();
        // Anchor the glass in the visible viewport even when TextView scrolls a long total.
        canvas.translate(getScrollX() + (getWidth() - 80 * scale) / 2,
                getScrollY() + (getHeight() - 72 * scale) / 2);
        canvas.scale(scale, scale);
        paint.setStyle(Paint.Style.FILL);
        recess(canvas, 0, 0, 0xff141717);
        recess(canvas, 1, 2, isPressed() ? 0xffd78232 : isFocused() ? 0xffd1edff :
                isHovered() ? 0xffffbe69 : 0xff928370);
        recess(canvas, 3, 3, 0xff080807);
        recess(canvas, 4, 6, 0xff554636);
        recess(canvas, 5, 5, 0xff030303);
        recess(canvas, 7, 9, 0xff100b08);

        CharSequence value = getText();
        int units = 8 * value.length() - 2;
        float dx = Math.min(4.25f, 60f / Math.max(1, units));
        float dy = Math.min(4.25f, dx * 1.35f);
        canvas.translate(40 - units * dx / 2, 36 - dy * 5 + (isPressed() ? 1 : 0));
        canvas.scale(dx, dy);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeJoin(Paint.Join.ROUND);
        for (int i = 0; i < value.length(); i++) {
            char ch = value.charAt(i);
            Path glyph = GLYPHS[ch == '-' ? 10 : ch - '0'];
            paint.setStrokeWidth(1.12f);
            paint.setColor(0xffffa51d);
            paint.setShadowLayer(1.65f, 0, 0, 0xffff6200);
            canvas.drawPath(glyph, paint);
            paint.clearShadowLayer();
            paint.setPathEffect(mesh);
            paint.setStrokeWidth(.76f);
            paint.setColor(0xffffe384);
            canvas.drawPath(glyph, paint);
            paint.setPathEffect(null);
            canvas.translate(8, 0);
        }
        canvas.restore();
    }
}
