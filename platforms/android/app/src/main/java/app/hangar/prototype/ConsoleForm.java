package app.hangar.prototype;

import android.app.AlertDialog;
import android.text.InputType;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import com.chaquo.python.PyObject;
import java.util.List;
import java.util.Locale;
import java.util.function.IntSupplier;
import static app.hangar.prototype.ConsoleSkin.*;
import android.widget.*;

final class ConsoleForm {
    final TabletActivity host;
    final LinearLayout body;
    final ScrollView scroll;
    private final BridgeDialog frame;
    private int group;

    ConsoleForm(TabletActivity host) {
        this.host = host;
        frame = ConsoleSkin.dialog(host);
        scroll = new ScrollView(host);
        body = new LinearLayout(host);
        body.setOrientation(LinearLayout.VERTICAL);
        body.setPadding(host.dp(18),host.dp(8),host.dp(18),host.dp(8));
        body.setFocusableInTouchMode(true);
        scroll.addView(body);
        body.setBackgroundColor(PANEL);
    }

    TextView label(String value) {
        TextView text = new TextView(host);
        text.setText(value);
        text.setTextSize(15);
        text.setTextColor(INK);
        text.setPadding(0,host.dp(3),0,host.dp(3));
        body.addView(text);
        return text;
    }

    LinearLayout row() {
        LinearLayout row = new LinearLayout(host);
        row.setGravity(Gravity.CENTER_VERTICAL);
        body.addView(row);
        return row;
    }

    void player(int side) {
        frame.player(side,host.playerName(side));
    }

    void section(String name) {
        LinearLayout strip = row();
        strip.setPadding(0,host.dp(9),0,host.dp(5));
        TextView code = title(host,String.format(Locale.ROOT,"%02d",++group),14);
        code.setTypeface(digits(host));
        code.setBackground(plate(host,0xffede7d9,CREAM,0xffad9e8b));
        code.setTextColor(WELL);
        strip.addView(code,host.dp(34),host.dp(24));
        TextView heading = title(host,name,16);
        heading.setSingleLine(false);
        heading.setGravity(Gravity.START);
        heading.setPadding(host.dp(9),0,0,0);
        strip.addView(heading,new LinearLayout.LayoutParams(0,-2,1));
        TextView vent = title(host,"⁄ ⁄ ⁄ ⁄ ⁄",16);
        vent.setTextColor(EDGE);
        strip.addView(vent);
    }

    private void well(EditText field) {
        field.setMinHeight(host.dp(48));
        field.setTextColor(INK);
        field.setTypeface(font(host));
        field.setBackground(plate(host,0xff111617,WELL,EDGE));
        field.setPadding(host.dp(10),host.dp(4),host.dp(10),host.dp(4));
    }

    Button button(LinearLayout row, String title, Runnable click) {
        Button b = ConsoleSkin.button(host);
        b.setText(title);
        b.setMinHeight(host.dp(48));
        b.setOnClickListener(v -> click.run());
        row.addView(b,new LinearLayout.LayoutParams(0,-2,1));
        return b;
    }

    EditText number(String title, int value, int min, int max) {
        return number(title,value,min,max,false);
    }

    EditText number(String title, int value, int min, int max, boolean quick) {
        section(title);
        LinearLayout row = row();
        EditText field = new EditText(host);
        well(field);
        field.setSingleLine();
        field.setInputType(InputType.TYPE_CLASS_NUMBER | (min < 0 ? InputType.TYPE_NUMBER_FLAG_SIGNED : 0));
        field.setText(String.valueOf(value));
        field.setSelectAllOnFocus(true);
        field.setGravity(Gravity.CENTER);
        field.setContentDescription(title);
        if (quick) button(row,"−5",() -> step(field,-5,min,max));
        button(row,"−1",() -> step(field,-1,min,max));
        row.addView(field,new LinearLayout.LayoutParams(0,-2,2));
        button(row,"+1",() -> step(field,1,min,max));
        if (quick) button(row,"+5",() -> step(field,5,min,max));
        return field;
    }

    private void step(EditText field, int delta, int min, int max) {
        int n;
        try { n = Integer.parseInt(field.getText().toString()); }
        catch (NumberFormatException e) { n = 0; }
        field.setText(String.valueOf(Math.max(min, Math.min((long) max, (long)n + delta))));
    }

    int value(EditText field, int min, int max) {
        try {
            int n = Integer.parseInt(field.getText().toString().trim());
            if (n >= min && n <= max) return n;
        } catch (NumberFormatException ignored) { }
        field.requestFocus();
        throw new IllegalArgumentException("Check " + field.getContentDescription() + ".");
    }

    EditText text(String title, String value) {
        section(title);
        EditText edit = new EditText(host);
        well(edit);
        edit.setText(value);
        edit.setContentDescription(title);
        body.addView(edit);
        return edit;
    }

    Spinner choices(String title, String[] values, int current) {
        section(title);
        Spinner spinner = BridgeDialog.spinner(host);
        spinner.setBackground(plate(host,0xff394548,0xff242c2e,EDGE));
        spinner.setContentDescription(title);
        spinner.setMinimumHeight(host.dp(48));
        spinner.setAdapter(new ArrayAdapter<String>(host,android.R.layout.simple_spinner_dropdown_item,values){
            @Override public View getView(int index,View recycled,android.view.ViewGroup parent) {
                TextView item=(TextView)super.getView(index,recycled,parent);
                item.setTextColor(INK);
                item.setTypeface(font(host));
                item.setText(getItem(index)+"   ▾");
                item.setSingleLine(false);
                return item;
            }
        });
        spinner.setSelection(current);
        body.addView(spinner);
        return spinner;
    }

    IntSupplier segments(String heading, int count, int initial) {
        section(heading);
        int[] selection = {initial};
        RadioButton[] keys = new RadioButton[count];
        int columns = Math.min(count,host.getResources().getConfiguration().screenWidthDp < 800 ? 5 : 10);
        LinearLayout line = null;
        for (int i=0; i<count; i++) {
            if (i%columns==0) line=row();
            int index = i;
            RadioButton key = keys[i] = new RadioButton(host);
            key.setText(String.format(Locale.ROOT,"%02d",i+1));
            key.setButtonDrawable(null);
            key.setGravity(Gravity.CENTER);
            key.setTypeface(font(host));
            key.setTextColor(INK);
            BridgeDialog.selectable(key);
            key.setChecked(initial==i+1);
            key.setOnClickListener(v -> {
                selection[0]=index+1;
                for (int j=0; j<count; j++) keys[j].setChecked(index==j);
            });
            line.addView(key,new LinearLayout.LayoutParams(0,host.dp(50),1));
        }
        return ()->selection[0];
    }

    private Runnable onRosterChange;
    void onRosterChange(Runnable action) {
        onRosterChange = action;
        action.run();
    }

    IntSupplier roster(String heading, List<PyObject> units, List<String> labels, List<String> systems, int initial) {
        section(heading);
        int[] selection = {initial};
        int columns = host.getResources().getConfiguration().screenWidthDp < 700 ? 2 : 3;
        LinearLayout line = null;
        LinearLayout[] cards = new LinearLayout[units.size()];
        TextView[] badges = new TextView[units.size()];
        Runnable refresh = () -> {
            for (int j=0; j<cards.length; j++) {
                boolean active = selection[0]==j;
                cards[j].setSelected(active);
                cards[j].setBackground(plate(host,active?0xff614731:0xff384345,active?0xff412f23:WELL,active?AMBER:EDGE));
                badges[j].setText(active ? "✓" : "");
                badges[j].setBackground(plate(host,active ? AMBER : WELL,active ? AMBER : WELL,EDGE));
            }
        };
        for (int i=0; i<units.size(); i++) {
            if (i%columns==0) {
                line=row();
                line.setGravity(Gravity.CENTER);
                line.setWeightSum(columns);
            }
            int index=i;
            PyObject u=units.get(i);
            int side=u.get("player").toInt();
            LinearLayout tile=cards[i]=new LinearLayout(host);
            tile.setOrientation(LinearLayout.VERTICAL);
            tile.setFocusable(true);
            tile.setPadding(host.dp(4),host.dp(4),host.dp(4),host.dp(6));
            FrameLayout art=new FrameLayout(host);
            ImageView img=new ImageView(host);
            img.setScaleType(ImageView.ScaleType.CENTER_CROP);
            img.setImageDrawable(portrait(host,u));
            art.addView(img,-1,-1);
            TextView slot=title(host,String.format(Locale.ROOT,"P%d  %02d",side+1,u.get("slot").toInt()),13);
            slot.setTextColor(WELL);
            slot.setBackground(plate(host,TEAM[side],TEAM[side],WELL));
            art.addView(slot,host.dp(49),host.dp(24));
            TextView check=badges[i]=title(host,"",15);
            check.setTextColor(WELL);
            art.addView(check,new FrameLayout.LayoutParams(host.dp(24),host.dp(24),Gravity.END));
            tile.addView(art,-1,host.dp(108));
            TextView name=title(host,labels.get(i),14);
            name.setSingleLine(false);
            tile.addView(name);
            String system = systems.get(i);
            String status = system==null ? "HP "+u.get("hp")+"/"+u.get("card").get("hp")+"   ·   Energy "+u.get("energy")
                    : "RWS   ·   HP "+u.get("remote_weapon_hp").asMap().get(PyObject.fromJava(system));
            tile.addView(title(host,status,12));
            tile.setOnClickListener(v->{
                selection[0]=index;
                refresh.run();
                if (onRosterChange != null) onRosterChange.run();
            });
            LinearLayout.LayoutParams cell=new LinearLayout.LayoutParams(0,-1,1);
            cell.setMargins(host.dp(3),host.dp(3),host.dp(3),host.dp(3));
            line.addView(tile,cell);
        }
        refresh.run();
        return ()->selection[0];
    }

    private LinearLayout display(String caption, VictoryPoints value) {
        LinearLayout column = new LinearLayout(host);
        column.setOrientation(LinearLayout.VERTICAL);
        column.setGravity(Gravity.CENTER);
        column.addView(title(host,caption,12));
        column.addView(value,host.dp(88),host.dp(74));
        return column;
    }

    void projection(int side, Spinner owner, EditText field, int award) {
        section("Score preview");
        LinearLayout strip = row();
        strip.setGravity(Gravity.CENTER);
        VictoryPoints current = new VictoryPoints(host), projected = new VictoryPoints(host);
        TextView delta = title(host,"",16);
        delta.setTextColor(AMBER);
        strip.setBackground(plate(host,WELL,0xff202728,EDGE));
        strip.setPadding(0,host.dp(6),0,host.dp(6));
        strip.addView(display("CURRENT",current));
        delta.setPadding(host.dp(18),0,host.dp(18),0);
        strip.addView(delta);
        strip.addView(display("NEW TOTAL",projected));
        Runnable update = () -> {
            int selected = owner==null ? side : owner.getSelectedItemPosition();
            if (selected<0) return;
            player(selected);
            long total = host.match().callAttr("total",selected).toLong();
            current.setText(String.format(Locale.ROOT,"%02d",total));
            try {
                int points = field==null ? award : Integer.parseInt(field.getText().toString().trim());
                delta.setText(String.format(Locale.ROOT,"%+d VP   →",points));
                projected.setText(String.format(Locale.ROOT,"%02d",total+points));
            } catch (NumberFormatException invalid) {
                delta.setText("—");
                projected.setText("--");
            }
        };
        if (field!=null) field.addTextChangedListener(new TextWatcher() {
            public void afterTextChanged(Editable text) { update.run(); }
            public void beforeTextChanged(CharSequence s,int a,int b,int c) {}
            public void onTextChanged(CharSequence s,int a,int b,int c) {}
        });
        if (owner!=null) owner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
            public void onItemSelected(AdapterView<?> p,View v,int i,long id) { update.run(); }
            public void onNothingSelected(AdapterView<?> p) {}
        });
        update.run();
    }

    private AlertDialog dialog;
    void dismiss() { dialog.dismiss(); }

    void enableSubmit(boolean enabled) {
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(enabled);
    }

    // An optional second confirmation uses the same validation and save path.
    private String alternative, regularLabel;
    void regularLabel(String label) {
        regularLabel = label;
        if (dialog != null) dialog.getButton(AlertDialog.BUTTON_POSITIVE).setText(label);
    }
    void alternative(String label) {
        alternative = label;
        if (dialog != null) {
            Button button = dialog.getButton(AlertDialog.BUTTON_NEUTRAL);
            button.setText(label);
            button.setVisibility(label.isEmpty() ? View.GONE : View.VISIBLE);
        }
    }

    interface Submit { boolean save(); }
    interface Choice { boolean save(boolean alternate); }
    void show(String title, String submit, Submit onSubmit) {
        showChoice(title, submit, unused -> onSubmit.save());
    }

    void showChoice(String title, String submit, Choice onSubmit) {
        TextView error = label("");
        error.setVisibility(View.GONE);
        error.setTextColor(0xffffa090);
        error.setAccessibilityLiveRegion(android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE);
        if (alternative != null) frame.setNeutralButton(" ",null);
        dialog = frame.setTitle(title).setView(scroll)
                .setNegativeButton("Cancel",null).setPositiveButton(regularLabel == null ? submit : regularLabel,null).create();
        dialog.show();
        int width = host.getResources().getDisplayMetrics().widthPixels;
        dialog.getWindow().setLayout(Math.min(host.dp(790),width-host.dp(28)),-2);
        View.OnClickListener confirm = v -> {
            try { if (onSubmit.save(v == dialog.getButton(AlertDialog.BUTTON_NEUTRAL))) dialog.dismiss(); }
            catch (IllegalArgumentException e) { error.setText(e.getMessage()); error.setVisibility(View.VISIBLE); scroll.post(()->scroll.smoothScrollTo(0,body.getHeight())); }
        };
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(confirm);
        if (alternative != null) {
            alternative(alternative);
            dialog.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener(confirm);
        }
    }
}
