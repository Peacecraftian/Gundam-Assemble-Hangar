package app.hangar.prototype;

import android.graphics.drawable.Drawable;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import com.chaquo.python.PyException;
import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import java.util.HashSet;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import static app.hangar.prototype.ConsoleSkin.*;

/** Two side panels flanking the shared Tactics card viewer. */
final class DeckDesk {
    private final TacticsActivity host;
    private final PyObject session;
    private final HashSet<String> eligible = new HashSet<>();
    private int side;
    private boolean only = true, reveal;
    private String zone = "hand";
    private LinearLayout access, actions, tabs, slots;
    private ScrollView scroll;
    private TextView heading, count, status;
    private Button footer;
    private final boolean compact;

    DeckDesk(TacticsActivity host) {
        this.host = host;
        compact = host.getResources().getConfiguration().screenWidthDp < 1050;
        session = Python.getInstance().getModule("tablet").callAttr("Session",host.getFilesDir().toString());
        if (available()) loadPool();
    }
    boolean available() { return session.get("match") != null; }
    void close() { session.callAttr("close"); }
    boolean includes(String number) { return !only || eligible.contains(number); }
    private int px(int n) { return dp(host,n); }

    private void loadPool() {
        eligible.clear();
        for (PyObject id:session.callAttr("eligible_cards",side).asList()) eligible.add(id.toString());
    }

    private LinearLayout column() {
        LinearLayout box = new LinearLayout(host);
        box.setOrientation(LinearLayout.VERTICAL);
        return box;
    }
    private LinearLayout row(LinearLayout parent) {
        LinearLayout strip = new LinearLayout(host);
        strip.setGravity(Gravity.CENTER_VERTICAL);
        parent.addView(strip,-1,-2);
        return strip;
    }
    private LinearLayout panel(LinearLayout parent, Drawable surface) {
        LinearLayout box = column();
        box.setBackground(surface);
        int p = px(compact ? 6 : 10);
        box.setPadding(p,p,p,p);
        LinearLayout.LayoutParams cell = new LinearLayout.LayoutParams(0,-1,.80f);
        cell.setMargins(px(4),0,px(4),0);
        parent.addView(box,cell);
        return box;
    }
    private Button key(String text, Runnable click) {
        Button b = button(host);
        b.setText(text);
        b.setTextSize(compact ? 12 : 14);
        b.setOnClickListener(v -> click.run());
        return b;
    }
    private void segment(LinearLayout line,String name,boolean selected,Runnable click) {
        Button b = key(name,click);
        if (selected) CardPanel.key(b,false);
        b.setSelected(selected);
        b.setPadding(px(2),0,px(2),0);
        line.addView(b,new LinearLayout.LayoutParams(0,-2,1));
    }
    private TextView label(LinearLayout box,String text,int size) {
        TextView view = title(host,text,size);
        view.setSingleLine(false);
        view.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        view.setPadding(px(6),px(3),px(6),px(3));
        box.addView(view,-1,-2);
        return view;
    }
    private TextView header(LinearLayout parent,String name) {
        TextView text = title(host,name,compact?15:18);
        text.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
        text.setPadding(px(8),0,px(4),0);
        parent.addView(text,new LinearLayout.LayoutParams(0,px(40),1));
        parent.setBackground(plate(host,0xff414d4e,0xff2c3233,EDGE));
        return text;
    }

    void left(LinearLayout desk) {
        LinearLayout box = panel(desk,CardPanel.smoothSurround(host));
        header(row(box),"Squad access");
        ScrollView body = new ScrollView(host);
        box.addView(body,new LinearLayout.LayoutParams(-1,0,1));
        access = column();
        body.addView(access);
        actions = column();
        box.addView(actions,-1,-2);
    }

    void right(LinearLayout desk) {
        LinearLayout box = panel(desk,plate(host,0xff30393b,PANEL,EDGE));
        LinearLayout strip = row(box);
        heading = header(strip,"Deck");
        count = title(host,"",14);
        count.setTextColor(WELL);
        count.setBackground(plate(host,0xfff8f2e2,CREAM,0xff9d927e));
        LinearLayout.LayoutParams badge = new LinearLayout.LayoutParams(px(64),px(28));
        badge.setMarginEnd(px(5));
        strip.addView(count,badge);
        tabs = column();
        box.addView(tabs,-1,-2);
        scroll = new ScrollView(host);
        scroll.setScrollbarFadingEnabled(false);
        box.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        slots = column();
        scroll.addView(slots);
        status = label(box,"",13);
        status.setGravity(Gravity.CENTER);
        footer = key("",()->{});
        box.addView(footer,-1,-2);
    }

    private void reset() {
        reveal=false;
        scroll.scrollTo(0,0);
        host.resetLibrary();
    }

    boolean hideHand() {
        if (!reveal) return false;
        reset();
        return true;
    }

    private void change(String action,String number) {
        if (action.isEmpty()) return;
        try {
            session.callAttr("deck_action",side,action,number);
        } catch (PyException error) {
            session.callAttr("reload_match");
            if (!available()) { host.finish(); return; }
            loadPool();
            reset();
            dialog(host).setTitle("Check the deck").setMessage(error.getMessage()).setPositiveButton("Close",null).show();
            return;
        }
        if (action.equals("add") || action.equals("remove")) {
            update(host.previewNumber());
            if(action.equals("add")) scroll.post(()->scroll.fullScroll(View.FOCUS_DOWN));
        } else {
            if (!action.equals("play") && !action.equals("attach") && !action.equals("detach")) {
                zone="hand";
                reset();
            } else host.resetLibrary();
        }
    }

    private void player(int index) {
        PyObject match=session.get("match");
        String name=match.get("players").asList().get(index).toString();
        boolean locked=match.get("decks").asList().get(index).get("locked").toBoolean();
        Button b=key("P"+(index+1)+"   "+name+(locked?"   ✓":""),()->{
            if(side==index)return;
            side=index;
            zone="hand";
            only=true;
            loadPool();
            reset();
        });
        b.setSingleLine();
        b.setEllipsize(android.text.TextUtils.TruncateAt.END);
        b.setBackground(CardPanel.playerPlate(host,index));
        b.setPadding(px(11),0,px(11),0);
        b.setTextColor(index==side ? AMBER : INK);
        b.setSelected(index==side);
        b.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams cell=new LinearLayout.LayoutParams(-1,px(compact?48:54));
        cell.topMargin=px(5);
        access.addView(b,cell);
    }

    private void showAccess(JSONObject data,String number) {
        access.removeAllViews();
        player(0);
        player(1);
        LinearLayout filters = row(access);
        segment(filters,"Eligible",only,()->{only=true;reset();});
        segment(filters,"All cards",!only,()->{only=false;reset();});
        LinearLayout info = column();
        info.setBackground(CardPanel.well(host));
        info.setPadding(px(8),px(8),px(8),px(8));
        access.addView(info,-1,-2);
        String unit=data.optString("unit_number");
        if (!unit.isEmpty()) {
            ImageView photo = new ImageView(host);
            photo.setImageDrawable(art(host, sortieImage(host, unit, data.optString("image"))));
            photo.setContentDescription(data.optString("unit") + " · " + unit);
            photo.setScaleType(ImageView.ScaleType.FIT_CENTER);
            photo.setAdjustViewBounds(true);
            photo.setMaxHeight(px(compact ? 120 : 196));
            CardPanel.eligibilityBezel(photo);
            LinearLayout.LayoutParams bounds = new LinearLayout.LayoutParams(-2, -2);
            bounds.gravity = Gravity.CENTER_HORIZONTAL;
            info.addView(photo, bounds);
        }
        if (!number.isEmpty()) {
            boolean ok=data.optBoolean("eligible");
            label(info,ok?"✓  Eligible":"Unavailable",16).setTextColor(ok?0xffb2d98a:AMBER);
        }
        label(info,data.optString("reason"),13);
        if (!unit.isEmpty()) label(info,data.optString("unit"),16);
        String need=data.optString("requirement");
        if(!need.isEmpty()) label(info,need,14).setTextColor(CREAM);
        if (unit.isEmpty()) {
            label(info,"Draw sequence",14).setTextColor(CREAM);
            label(info,"3 at setup   ·   3 each new phase",13);
        }
        actions.removeAllViews();
        String action=data.optString("primary_action");
        if (!data.optString("secondary").isEmpty() && !action.isEmpty())
            actions.addView(key("Attach",()->change("attach",number)),-1,-2);
        if (!data.optString("primary").isEmpty()) {
            Button b=key(data.optString("primary"),()->change(action,number));
            CardPanel.key(b,true);
            if (action.equals("add")) {
                b.setCompoundDrawablesRelative(hazard(host),null,null,null);
                b.setPadding(px(12),0,px(12),0);
            }
            b.setEnabled(!action.isEmpty());
            actions.addView(b,-1,px(54));
        }
    }

    private void tab(LinearLayout line,String text,String value) {
        segment(line,text,zone.equals(value),()->{zone=value; reset();});
    }

    void update(String number) {
        JSONObject data;
        try {
            data=new JSONObject(session.callAttr("deck_state",side,number,zone,reveal).toString());
        } catch (JSONException invalid) { throw new IllegalStateException(invalid); }
        showAccess(data,number);
        boolean locked=data.optBoolean("locked");
        heading.setText(data.optString("heading"));
        count.setText(data.optString("counter"));
        boolean finished=session.get("match").get("winner")!=null;
        status.setText(finished?"Match complete":data.optString("status"));
        String action=data.optString("footer_action");
        footer.setText(data.optString("footer"));
        footer.setOnClickListener(v->change(action,number));
        footer.setEnabled(!action.isEmpty());
        if (action.equals("lock") || action.equals("draw")) CardPanel.key(footer,true);
        else finish(footer,0xff425053,0xff303a3c,EDGE,INK);
        tabs.removeAllViews();
        if (data.optBoolean("started")) {
            LinearLayout strip=row(tabs);
            tab(strip,"Hand","hand");
            tab(strip,"Active","attached");
            tab(strip,"Used","discard");
            if (zone.equals("hand"))
                tabs.addView(key(data.optString("alternate"),()->{
                    reveal=!reveal;
                    host.resetLibrary();
                }),-1,-2);
        }
        slots.removeAllViews();
        JSONArray cards=data.optJSONArray("rows");
        if (locked && cards.length()==0) {
            label(slots,!data.optBoolean("started")?"Draw your opening hand":
                    zone.equals("hand")&&!reveal?"Hand concealed":"No cards here",14);
        }
        // A custom match can have arbitrarily many phases. Don't allocate
        // an unbounded list of placeholder views beyond the published library.
        int total=locked?cards.length():Math.min(data.optInt("limit"),eligible.size()+1);
        for (int i=0;i<total;i++) {
            String id=cards.optString(i,"");
            TacticsActivity.Card card=host.find(id);
            LinearLayout line=row(slots);
            boolean selected=!id.isEmpty() && id.equals(number);
            line.setBackground(plate(host,selected?0xff59402a:0xff293234,WELL,selected?AMBER:0xff384143));
            line.setPadding(px(4),px(2),px(4),px(2));
            TextView index=title(host,String.format(Locale.ROOT,"%02d",i+1),13);
            index.setTypeface(digits(host));
            index.setBackground(plate(host,0xfff2e7d3,CREAM,0xff928877));
            index.setTextColor(WELL);
            line.addView(index,px(27),px(26));
            if (card!=null && (locked || !compact)) {
                ImageView art=new ImageView(host);
                art.setImageBitmap(host.thumbnail(card));
                art.setScaleType(ImageView.ScaleType.FIT_CENTER);
                int height = locked && !compact ? 76 : 44;
                LinearLayout.LayoutParams face = new LinearLayout.LayoutParams(px(height*5/7),px(height));
                face.setMarginStart(px(6));
                line.addView(art,face);
            }
            TextView name=title(host,card==null?id:card.name,compact?12:14);
            name.setSingleLine(false);
            name.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
            name.setPadding(px(6),0,px(2),0);
            name.setMinHeight(px(48));
            line.addView(name,new LinearLayout.LayoutParams(0,-2,1));
            if (card!=null) line.setOnClickListener(v->host.draw(card,0));
            if (!locked && !finished) {
                Button remove=key(id.isEmpty()?"+":"−",()->change(id.isEmpty()?"add":"remove",id.isEmpty()?number:id));
                remove.setEnabled(!id.isEmpty() || data.optString("primary_action").equals("add"));
                remove.setContentDescription(id.isEmpty()?"Add selected card":"Remove "+name.getText());
                line.addView(remove,px(44),px(48));
            }
        }
    }
}
