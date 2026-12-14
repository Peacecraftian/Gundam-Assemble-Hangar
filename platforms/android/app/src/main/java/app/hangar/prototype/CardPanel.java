package app.hangar.prototype;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Bitmap;
import android.graphics.BitmapShader;
import android.graphics.Shader;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.InsetDrawable;
import android.graphics.drawable.LayerDrawable;
import android.graphics.drawable.PaintDrawable;
import android.graphics.drawable.StateListDrawable;
import android.view.Gravity;
import android.widget.Button;
import java.util.Random;

import static app.hangar.prototype.ConsoleSkin.dp;

/** Selected card materials and shared Match Console keys. Insets preserve each touch area. */
final class CardPanel {
    static final int WELL = 0xff1b1a19;
    private static final int TRACK = 0xff272523;

    private static Drawable layer(Context c, int radius, int topColor, int bottomColor,
                                  int side, int top, int bottom) {
        GradientDrawable d = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{topColor, bottomColor});
        d.setCornerRadius(dp(c, radius));
        return new InsetDrawable(d, dp(c, side), dp(c, top), dp(c, side), dp(c, bottom));
    }

    static void eligibilityBezel(android.widget.ImageView photo) {
        Context c = photo.getContext();
        GradientDrawable seat = new GradientDrawable();
        seat.setColor(WELL);
        seat.setCornerRadius(dp(c, 5));
        photo.setBackground(seat);
        photo.setClipToOutline(true);
        GradientDrawable rim = new GradientDrawable();
        rim.setCornerRadius(dp(c, 5));
        rim.setStroke(2, 0xff918474);
        photo.setForeground(rim);
        photo.setPadding(3, 3, 3, 3);
    }

    private static LayerDrawable stack(Drawable... layers) {
        LayerDrawable stack = new LayerDrawable(layers);
        stack.setPaddingMode(LayerDrawable.PADDING_MODE_STACK);
        return stack;
    }

    static Drawable surround(Context c) {
        Bitmap tile = Bitmap.createBitmap(96, 96, Bitmap.Config.ARGB_8888);
        Random grain = new Random(71);
        for (int y = 0; y < tile.getHeight(); y++) {
            for (int x = 0; x < tile.getWidth(); x++) {
                tile.setPixel(x, y, grain.nextBoolean() ? 0x06fff2df : 0x180e0d0c);
            }
        }
        // The grain follows the inner plate, including its transparent corners.
        PaintDrawable finish = new PaintDrawable();
        finish.setCornerRadius(dp(c, 6));
        finish.getPaint().setShader(new BitmapShader(tile, Shader.TileMode.REPEAT, Shader.TileMode.REPEAT));
        return stack(smoothSurround(c), new InsetDrawable(finish, dp(c, 3)));
    }

    static Drawable smoothSurround(Context c) {
        return stack(layer(c, 9, 0xff100f0e, 0xff100f0e, 0, 0, 0),
                layer(c, 8, 0xffaa9984, 0xff655a4e, 1, 1, 1),
                layer(c, 7, 0xff4c433a, 0xff191715, 2, 2, 2),
                layer(c, 6, 0xff302d2a, 0xff272523, 3, 3, 3));
    }

    static final int PLAYER_TAG = 0xffeac597;
    static final int[] PLAYER_INK = {0xffe2f0e8, 0xffffd9c4};

    static Drawable playerPlate(Context c, int side) {
        boolean blue = side == 0;
        LayerDrawable plate = stack(layer(c, 6, 0xff100f0e, 0xff100f0e, 0, 0, 0),
                layer(c, 5, blue ? 0xff537571 : 0xff965e4c, 0xff141312, 1, 1, 1),
                layer(c, 4, blue ? 0xff0d2021 : 0xff261512, blue ? 0xff385b59 : 0xff713d32, 2, 2, 2),
                layer(c, 3, blue ? 0xff244544 : 0xff593128, blue ? 0xff172e30 : 0xff40221e, 3, 3, 4));
        int size = dp(c, 4), inset = dp(c, 4);
        for (int corner : new int[]{Gravity.TOP | Gravity.LEFT, Gravity.TOP | Gravity.RIGHT,
                Gravity.BOTTOM | Gravity.LEFT, Gravity.BOTTOM | Gravity.RIGHT}) {
            GradientDrawable head = new GradientDrawable();
            head.setShape(GradientDrawable.OVAL);
            head.setGradientType(GradientDrawable.RADIAL_GRADIENT);
            head.setGradientCenter(.42f, .4f);
            head.setGradientRadius(size * .5f);
            head.setColors(new int[]{0xfffff3c6, 0xffd4ab63, 0xff99682f, 0xff6f451f});
            head.setStroke(Math.max(1, size / 8), 0xff160f09);
            int index = plate.addLayer(head);
            plate.setLayerSize(index, size, size);
            plate.setLayerGravity(index, corner);
            plate.setLayerInset(index, inset, inset, inset, inset);
        }
        return plate;
    }

    static Drawable well(Context c) {
        return stack(layer(c, 6, 0xff100f0e, 0xff918474, 0, 0, 0),
                layer(c, 5, 0xff100f0e, WELL, 1, 1, 1),
                layer(c, 4, WELL, WELL, 2, 3, 2));
    }

    private static Drawable cap(Context c, boolean amber, boolean down, boolean focus, boolean disabled) {
        int edge = focus ? 0xffd1edff : down && !disabled ? 0xffffad42 : 0xff140f0c;
        int rim = disabled ? 0xff827064 : amber ? 0xffffeaac : 0xfffff6db;
        int skirt = disabled ? 0xff342a24 : amber ? 0xff914b12 : 0xff806447;
        int top = disabled ? 0xff5c5047 : amber ? 0xffffcb73 : 0xfff2e4c9;
        int bottom = disabled ? 0xff493d36 : amber ? 0xffefa034 : 0xffd6bf9e;
        int y = down ? 4 : 1;
        int depth = down ? 2 : 5;
        return stack(layer(c, 6, edge, edge, 0, 0, 0),
                layer(c, 5, rim, skirt, 1, y, 1),
                layer(c, 4, rim, skirt, 3, y, depth),
                layer(c, 4, top, bottom, 4, y + 1, depth + 1));
    }

    static void key(Button b, boolean amber) {
        Context c = b.getContext();
        StateListDrawable states = new StateListDrawable();
        states.addState(new int[]{-android.R.attr.state_enabled}, cap(c, false, true, false, true));
        states.addState(new int[]{android.R.attr.state_pressed}, cap(c, amber, true, false, false));
        states.addState(new int[]{android.R.attr.state_focused}, cap(c, amber, false, true, false));
        states.addState(new int[]{}, cap(c, amber, false, false, false));
        b.setBackground(new InsetDrawable(states, dp(c, 1), dp(c, 3), dp(c, 1), dp(c, 3)));
        b.setTextColor(new ColorStateList(new int[][]{{-android.R.attr.state_enabled}, {}},
                new int[]{0xffc7b9a7, 0xff20150c}));
        b.setPadding(dp(c, 4), 0, dp(c, 4), dp(c, 3));
    }

    static Drawable token(Context c, boolean active) {
        return ConsoleSkin.plate(c, active ? 0xff66412c : TRACK, WELL, active ? ConsoleSkin.AMBER : 0xff403c37);
    }
}
