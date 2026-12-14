package app.hangar.prototype;

import android.app.AlertDialog;
import android.content.Context;
import android.content.DialogInterface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.InsetDrawable;
import android.graphics.drawable.StateListDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.*;

import static app.hangar.prototype.ConsoleSkin.*;

/** The same frame for forms, short questions, pickers and nested confirmations. */
final class BridgeDialog extends AlertDialog.Builder {
    private final Context context;
    private final LinearLayout bar;
    private final TextView title, plaque;
    private final Button close;

    BridgeDialog(Context c) {
        super(c);
        context = c;
        bar = new LinearLayout(c);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        int inset = dp(c, 7);
        bar.setPadding(inset, inset, inset, inset);
        bar.setBackground(plate(c, 0xfff1ebdd, 0xffd4cab7, 0xffa89d8c));
        Drawable icon = art(c, "console/sliders-vertical.png");
        if (icon != null) {
            ImageView mark = new ImageView(c);
            icon.mutate().setTint(WELL);
            mark.setImageDrawable(icon);
            mark.setPadding(inset,inset,inset,inset);
            mark.setBackground(plate(c, CREAM, CREAM, 0xff877f70));
            bar.addView(mark,dp(c,36),dp(c,36));
        }
        title = title(c,"",20);
        title.setSingleLine(false);
        title.setMaxLines(2);
        title.setTextColor(WELL);
        title.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        title.setPadding(dp(c,10),0,inset,0);
        bar.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        plaque = title(c,"",14);
        plaque.setMinWidth(dp(c,118));
        plaque.setMaxWidth(dp(c,Math.min(210,c.getResources().getConfiguration().screenWidthDp / 4)));
        plaque.setPadding(dp(c,14),0,dp(c,14),0);
        plaque.setVisibility(View.GONE);
        bar.addView(plaque,-2,dp(c,42));
        close = button(c);
        close.setText("×");
        close.setTextSize(22);
        close.setContentDescription("Close");
        LinearLayout.LayoutParams end = new LinearLayout.LayoutParams(dp(c,48),dp(c,48));
        end.setMarginStart(inset);
        bar.addView(close,end);
    }

    BridgeDialog player(int side, String name) {
        if (plaque.getTag() == null || !plaque.getTag().equals(side)) {
            plaque.setBackground(CardPanel.playerPlate(context, side));
            plaque.setPadding(dp(context,14),0,dp(context,14),0);
            plaque.setTag(side);
        }
        plaque.setText("P"+(side+1)+"   |   "+name);
        plaque.setVisibility(View.VISIBLE);
        return this;
    }

    @Override public BridgeDialog setTitle(CharSequence value) {
        super.setTitle(value);
        title.setText(value);
        return this;
    }

    @Override public BridgeDialog setCancelable(boolean allow) {
        super.setCancelable(allow);
        close.setVisibility(allow ? View.VISIBLE : View.GONE);
        return this;
    }

    @Override public BridgeDialog setItems(CharSequence[] items, DialogInterface.OnClickListener listener) {
        setAdapter(new ArrayAdapter<CharSequence>(context,android.R.layout.simple_list_item_1,items) {
            @Override public View getView(int i, View recycled, ViewGroup parent) {
                TextView row = (TextView)super.getView(i,recycled,parent);
                row.setSingleLine(false);
                row.setEllipsize(null);
                row.setTextColor(INK);
                row.setTypeface(font(context));
                row.setMinHeight(dp(context,54));
                row.setBackground(new InsetDrawable(plate(context,0xff394446,0xff293234,EDGE),dp(context,3)));
                row.setPadding(dp(context,16),dp(context,10),dp(context,16),dp(context,10));
                row.setLayoutParams(new AbsListView.LayoutParams(-1,-2));
                return row;
            }
        },listener);
        return this;
    }

    @Override public AlertDialog create() {
        setCustomTitle(bar);
        AlertDialog dialog = super.create();
        close.setOnClickListener(v -> dialog.cancel());
        dialog.setOnShowListener(ignored -> {
            Context c = context;
            dialog.getWindow().setDimAmount(.58f);
            dialog.getWindow().setBackgroundDrawable(new InsetDrawable(plate(c, PANEL, WELL, EDGE),dp(c,5)));
            TextView message = dialog.findViewById(android.R.id.message);
            if (message != null) message.setTextColor(INK);
            for (int which : new int[]{-1,-2,-3}) {
                Button b = dialog.getButton(which);
                if (b == null || b.getVisibility() != View.VISIBLE) continue;
                String label = b.getText().toString();
                b.setAllCaps(false);
                b.setTypeface(font(c));
                b.setMinHeight(dp(c,50));
                b.setMinimumWidth(dp(c,98));
                if (label.equals("Discard") || label.equals("Delete") || label.equals("Start match") || label.equals("Accept defeat")) {
                    finish(b,0xff764339,0xff492c29,0xffb47766,0xffffded4);
                } else if (which == DialogInterface.BUTTON_POSITIVE && !label.equals("Close") && !label.equals("OK")) {
                    primary(b);
                    b.setCompoundDrawablesRelative(hazard(c),null,null,null);
                    b.setCompoundDrawablePadding(dp(c,6));
                } else finish(b,0xff425053,0xff303a3c,EDGE,INK);
                b.setPadding(dp(c,16),0,dp(c,16),0);
            }
        });
        return dialog;
    }

    static Spinner spinner(Context c) {
        return new Spinner(c,Spinner.MODE_DIALOG) {
            @Override public boolean performClick() {
                if (getAdapter() == null) return false;
                String[] labels = new String[getCount()];
                for (int i=0; i<labels.length; i++) labels[i]=getItemAtPosition(i).toString();
                ConsoleSkin.dialog(c).setTitle(getContentDescription())
                        .setSingleChoiceItems(labels,getSelectedItemPosition(),(d,i)->{
                            setSelection(i);
                            d.dismiss();
                        }).setNegativeButton("Cancel",null).show();
                return true;
            }
        };
    }

    static void selectable(View v) {
        Context c = v.getContext();
        StateListDrawable faces = new StateListDrawable();
        faces.addState(new int[]{android.R.attr.state_focused},plate(c,0xff425053,WELL,0xffd1edff));
        faces.addState(new int[]{android.R.attr.state_checked},plate(c,0xff634731,0xff422e21,AMBER));
        faces.addState(new int[]{android.R.attr.state_pressed},plate(c,WELL,PANEL,AMBER));
        faces.addState(new int[0],plate(c,0xff384345,0xff293132,EDGE));
        v.setBackground(new InsetDrawable(faces,dp(c,2)));
    }
}
