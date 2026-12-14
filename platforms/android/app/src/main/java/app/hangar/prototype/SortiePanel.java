package app.hangar.prototype;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.drawable.Drawable;
import android.widget.ImageView;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.Locale;

import static app.hangar.prototype.ConsoleSkin.dp;

/** Mission Sortie's name strips, inspection well and mechanical counters. */
final class SortiePanel {
    private SortiePanel() {}

    static LinearLayout rail(Context c, String index, String title, boolean warm) {
        LinearLayout row = new LinearLayout(c);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setBackground(ConsoleSkin.plate(c, warm ? 0xff554f46 : 0xff414c4e,
                warm ? 0xff35322e : 0xff2c3537, warm ? 0xff746a5e : ConsoleSkin.EDGE));
        row.setPadding(dp(c,6),dp(c,4),dp(c,6),dp(c,4));
        TextView badge = tag(c, index);
        badge.setTypeface(ConsoleSkin.digits(c));
        row.addView(badge);
        TextView label = ConsoleSkin.title(c, title, 15);
        label.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        label.setPadding(dp(c,8),0,0,0);
        row.addView(label,new LinearLayout.LayoutParams(0,-2,1));
        return row;
    }

    static TextView tag(Context c, String text) {
        TextView tag = ConsoleSkin.title(c,text,12);
        tag.setTypeface(Typeface.MONOSPACE,Typeface.BOLD);
        tag.setTextColor(0xff302c25);
        tag.setBackground(ConsoleSkin.plate(c,0xfff6ecd8,0xffc4bca9,0xff201e1a));
        tag.setPadding(dp(c,7),dp(c,3),dp(c,7),dp(c,3));
        return tag;
    }

    /** Paint registration marks around the actual fitted card, leaving the well exposed. */
    static final class Inspection extends ImageView {
        private final RectF bounds = new RectF();
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

        Inspection(Context c) {
            super(c);
            setScaleType(ScaleType.FIT_CENTER);
            setBackground(CardPanel.well(c));
            int gap=dp(c,14);
            setPadding(gap,gap,gap,gap);
        }

        @Override protected void onDraw(Canvas canvas) {
            Drawable art=getDrawable();
            if (art!=null) {
                bounds.set(art.getBounds());
                getImageMatrix().mapRect(bounds);
                bounds.offset(getPaddingLeft(),getPaddingTop());
                int rim=dp(getContext(),2), gap=dp(getContext(),7), length=dp(getContext(),15);
                bounds.inset(-rim,-rim);
                paint.setColor(0xfff8f6ef);
                canvas.drawRoundRect(bounds,gap,gap,paint);
                bounds.inset(-gap,-gap);
                paint.setColor(ConsoleSkin.AMBER);
                paint.setStrokeWidth(dp(getContext(),1));
                canvas.drawLine(bounds.left,bounds.top,bounds.left+length,bounds.top,paint);
                canvas.drawLine(bounds.left,bounds.top,bounds.left,bounds.top+length,paint);
                canvas.drawLine(bounds.right,bounds.bottom,bounds.right-length,bounds.bottom,paint);
                canvas.drawLine(bounds.right,bounds.bottom,bounds.right,bounds.bottom-length,paint);
            }
            super.onDraw(canvas);
        }
    }

    static final class Counter extends LinearLayout {
        private final TextView[] digits = new TextView[2];
        private final String label;

        Counter(Context c, String label, String symbol, int color) {
            super(c);
            this.label = label;
            setOrientation(VERTICAL);
            setGravity(Gravity.CENTER);
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_YES);
            setBackground(ConsoleSkin.plate(c,0xff433f39,0xff302e2a,0xff191713));
            LinearLayout header = new LinearLayout(c);
            header.setGravity(Gravity.CENTER);
            TextView icon = new TextView(c);
            icon.setText(symbol);
            icon.setTextColor(color);
            icon.setTextSize(13);
            icon.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
            header.addView(icon);
            TextView title = ConsoleSkin.title(c,label,11);
            title.setPadding(dp(c,4),0,0,0);
            title.setTextColor(0xffe0d5be);
            header.addView(title);
            addView(header);
            header.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
            LinearLayout drums = new LinearLayout(c);
            drums.setPadding(dp(c,2),dp(c,2),dp(c,2),dp(c,2));
            drums.setBackground(ConsoleSkin.plate(c,Color.BLACK,0xff161512,0xff0e0e0c));
            addView(drums,new LayoutParams(-2,-2));
            for (int i=0;i<2;i++) {
                TextView digit = ConsoleSkin.title(c,"–",23);
                digit.setTextColor(0xfffff1d6);
                digit.setIncludeFontPadding(false);
                digit.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
                GradientDrawable face = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                        new int[]{0xff181819,0xff363739,0xff222222,0xff191919});
                face.setCornerRadius(dp(c,2));
                digit.setBackground(face);
                digit.setForeground(new android.graphics.drawable.ColorDrawable(0x99040301) {
                    @Override public void draw(Canvas canvas) {
                        int y = getBounds().centerY();
                        canvas.save();
                        canvas.clipRect(0,y,getBounds().width(),y+Math.max(1,dp(c,.7f)));
                        super.draw(canvas);
                        canvas.restore();
                    }
                });
                LayoutParams params = new LayoutParams(dp(c,24),dp(c,30));
                params.setMargins(dp(c,1),0,dp(c,1),0);
                drums.addView(digit,params);
                digits[i] = digit;
            }
            setValue(-1);
        }

        void setValue(int value) {
            String s = value < 0 ? "––" : String.format(Locale.ROOT,"%02d",value);
            digits[0].setText(s.substring(0,1));
            digits[1].setText(s.substring(1));
            setContentDescription(value<0 ? label : label+" "+value);
        }
    }
}
