package app.hangar.prototype;

import android.app.Dialog;
import android.graphics.BitmapFactory;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.*;
import com.chaquo.python.PyObject;
import org.json.*;
import java.io.*;
import java.util.List;
import java.util.Locale;

final class ServiceBay extends Dialog {
    private static final int MATCH=-1, WRAP=-2;
    static final int UPGRADE_TILE_HEIGHT_DP=74;
    private static final String[] CONDITIONS={"Disarm","Fracture","Slow"};
    private static final String[] CONDITION_ART={"disarmed-status","fractured-status","slow-status"};
    private static final String[] SHIELDS={"empty","active","spent"};
    private static final String[] SHIELD_LABELS={"Empty","Active","Inactive"};
    private final TabletActivity host;
    private final ConsoleMenus menus;
    private final PyObject unit,card;
    private final int id,side;
    private final boolean editable,wasDeployed;
    private boolean deployed;
    private final int[] shield=new int[5];
    private final CheckBox[] conditions=new CheckBox[3];
    private CheckBox keepOld;
    private final java.util.LinkedHashSet<String> launchSystems=new java.util.LinkedHashSet<>();
    private final java.util.ArrayList<Runnable> systemReadouts=new java.util.ArrayList<>();
    private BayCounter hp,energy,strength,speed;
    private TokenSchedule schedule;
    private EditText note;
    private final Runnable[] paintShields=new Runnable[5];
    private ScrollView scroll;
    private TextView notice;
    private Button deploy;
    private TextView deploymentLabel,summary;
    private String original;

    ServiceBay(TabletActivity host, ConsoleMenus menus){
        super(host,android.R.style.Theme_Material_NoActionBar);
        this.host=host;this.menus=menus;unit=host.unit();card=unit.get("card");
        id=unit.get("id").toInt();side=unit.get("player").toInt();editable=host.active();
        deployed=wasDeployed=unit.get("deployed").toBoolean();
        LinearLayout page=column(); ConsoleSkin.background(page);
        FrameLayout screen=new FrameLayout(host);
        screen.setFitsSystemWindows(true);
        screen.setBackgroundColor(0xff151a1c);
        page.setFocusableInTouchMode(true);
        page.setPadding(dp(10),dp(6),dp(10),dp(6));
        screen.addView(page,MATCH,MATCH);
        setContentView(screen);
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE|WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN);
        LinearLayout header=line(page);header.setBackground(ConsoleSkin.plate(host,0xfff1eadb,ConsoleSkin.CREAM,0xffa59f92));
        header.setPadding(dp(12),0,dp(4),0);
        ImageView logo=new ImageView(host);logo.setImageDrawable(ConsoleSkin.art(host,"console/gundam-assemble-hangar.png"));
        logo.setScaleType(ImageView.ScaleType.FIT_CENTER);header.addView(logo,dp(134),dp(42));
        TextView title=ConsoleSkin.title(host,"Service Bay",23);
        title.setTextColor(ConsoleSkin.WELL);
        title.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
        title.setPadding(dp(14),0,0,0);
        header.addView(title,weighted(1,WRAP));
        deploymentLabel=ConsoleSkin.title(host,"",13);
        deploymentLabel.setTypeface(Typeface.MONOSPACE,Typeface.BOLD);
        deploymentLabel.setBackground(ConsoleSkin.plate(host,0xff111616,ConsoleSkin.WELL,ConsoleSkin.EDGE));
        LinearLayout.LayoutParams socket=new LinearLayout.LayoutParams(dp(128),dp(36));
        socket.setMargins(dp(6),0,dp(6),0);
        header.addView(deploymentLabel,socket);
        deploy=button("Deploy",()->deployment(!deployed));
        if(editable)header.addView(deploy,dp(163),dp(50));
        LinearLayout tray=new LinearLayout(host);
        LinearLayout.LayoutParams space=new LinearLayout.LayoutParams(MATCH,0,1);space.setMargins(0,dp(6),0,dp(6));page.addView(tray,space);
        LinearLayout inspection=panel("01","Unit Inspection");tray.addView(inspection,weighted(.35f,MATCH));
        inspect(inspection);
        scroll=new ScrollView(host);scroll.setFillViewport(true);
        LinearLayout.LayoutParams right=weighted(.65f,MATCH);right.leftMargin=dp(6);tray.addView(scroll,right);
        LinearLayout controls=column();scroll.addView(controls);
        boolean wide=host.getResources().getConfiguration().screenWidthDp>=1080;
        LinearLayout upper=wide?line(controls):controls;
        LinearLayout state=panel("02","Unit State"),upgrades=panel("03","Upgrades");
        if(wide){
            upper.setGravity(Gravity.TOP);
            upper.setLayoutParams(new LinearLayout.LayoutParams(MATCH,WRAP,3));
            upper.addView(state,weighted(.42f,MATCH));
            LinearLayout.LayoutParams up=weighted(.58f,MATCH);up.leftMargin=dp(6);upper.addView(upgrades,up);
        }else {controls.addView(state);controls.addView(upgrades,separated());}
        buildState(state);buildUpgrades(upgrades);
        LinearLayout timing=panel("04","Timeline Token");LinearLayout.LayoutParams timeBox=separated();
        if(wide)timeBox.weight=2;
        controls.addView(timing,timeBox);
        schedule=new TokenSchedule(host,timing,unit,editable,true,this::draftChanged);
        LinearLayout notes=line(timing);
        notes.setLayoutParams(new LinearLayout.LayoutParams(MATCH,WRAP,1));
        notes.addView(caption("Token Notes"),dp(120),WRAP);
        note=new EditText(host);note.setSingleLine(true);note.setContentDescription("Unit note");
        note.setText(unit.get("note").toString());note.setEnabled(editable);
        note.setTextColor(ConsoleSkin.INK);note.setHintTextColor(0xffa8b2ad);note.setTextSize(14);
        note.setHint("Add a note for this unit…");
        note.setBackground(ConsoleSkin.plate(host,0xff14191b,ConsoleSkin.WELL,ConsoleSkin.EDGE));
        note.setPadding(dp(10),0,dp(10),0);
        notes.addView(note,weighted(1,dp(46)));
        note.addTextChangedListener(new TextWatcher(){
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){draftChanged();}
            public void afterTextChanged(Editable s){}
        });
        LinearLayout footer=line(page);ConsoleSkin.panel(footer,ConsoleSkin.PANEL);
        notice=caption("");notice.setTypeface(Typeface.MONOSPACE);notice.setTextSize(12);notice.setPadding(dp(10),0,dp(6),0);notice.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        footer.addView(notice,weighted(1,WRAP));
        footer.addView(button(editable?"Cancel":"Close",this::leave),dp(116),dp(52));
        if(editable){
            Button save=button("Save Unit",this::save);
            CardPanel.key(save,true);
            save.setCompoundDrawables(ConsoleSkin.hazard(host),null,null,null);
            save.setPadding(dp(16),0,dp(16),dp(3));
            footer.addView(save,dp(158),dp(52));
        }
        original=snapshot();deployment(deployed);
    }

    private int dp(int value){return host.dp(value);}
    private LinearLayout column(){LinearLayout v=new LinearLayout(host);v.setOrientation(LinearLayout.VERTICAL);return v;}
    private LinearLayout line(LinearLayout parent){LinearLayout r=new LinearLayout(host);r.setGravity(Gravity.CENTER_VERTICAL);parent.addView(r);return r;}
    private LinearLayout.LayoutParams weighted(float weight,int height){return new LinearLayout.LayoutParams(0,height,weight);}
    private LinearLayout.LayoutParams separated(){LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(MATCH,WRAP);p.topMargin=dp(6);return p;}
    private Button button(String text,Runnable pressed){Button b=ConsoleSkin.button(host);b.setText(text);b.setOnClickListener(v->pressed.run());return b;}
    private TextView caption(String label){TextView t=new TextView(host);t.setText(label);t.setTextColor(ConsoleSkin.INK);t.setTypeface(ConsoleSkin.font(host));t.setTextSize(14);return t;}
    private LinearLayout panel(String index,String title){
        LinearLayout v=column();
        boolean warm=index.equals("01");
        v.setBackground(warm?CardPanel.smoothSurround(host):
                ConsoleSkin.plate(host,0xff2d3637,ConsoleSkin.PANEL,ConsoleSkin.EDGE));
        int inset=dp(warm?11:8);
        v.setPadding(inset,inset,inset,inset);
        LinearLayout heading=SortiePanel.rail(host,index,title,warm);
        if(index.equals("04")){
            summary=ConsoleSkin.title(host,"",12);
            summary.setTypeface(Typeface.MONOSPACE);
            summary.setTextColor(ConsoleSkin.AMBER);
            heading.addView(summary);
        }
        v.addView(heading,MATCH,dp(37));
        return v;
    }

    private void inspect(LinearLayout inspection){
        LinearLayout identity=line(inspection);
        identity.setGravity(Gravity.CENTER_VERTICAL);
        identity.setBackground(CardPanel.playerPlate(host,side));
        identity.setPadding(dp(16),0,dp(16),0);
        LinearLayout.LayoutParams band=separated();
        band.height=dp(44);
        identity.setLayoutParams(band);
        boolean narrow=host.getResources().getConfiguration().screenWidthDp<1080;
        TextView tag=ConsoleSkin.title(host,(narrow?"P":"PLAYER ")+(side+1),11);
        tag.setTextColor(CardPanel.PLAYER_TAG);
        identity.addView(tag);
        TextView owner=ConsoleSkin.title(host,host.playerName(side),17);
        owner.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
        owner.setPadding(dp(9),0,dp(5),0);
        identity.addView(owner,weighted(1,WRAP));
        TextView slot=ConsoleSkin.title(host,String.format(Locale.ROOT,"SLOT %02d",unit.get("slot").toInt()),12);
        slot.setTextColor(ConsoleSkin.TEAM[side]);
        slot.setTypeface(Typeface.MONOSPACE);
        identity.addView(slot);
        LinearLayout names=line(inspection);
        names.setPadding(dp(2),dp(5),dp(2),0);
        TextView name=caption(card.get("name").toString());name.setTextSize(narrow?17:21);
        names.addView(name,weighted(1,WRAP));
        names.addView(SortiePanel.tag(host,card.get("number").toString()));
        TextView subtitle=caption(card.get("title").toString());
        subtitle.setTextColor(0xffd0c3b1);subtitle.setTypeface(Typeface.DEFAULT);
        inspection.addView(subtitle);
        ImageView art=new SortiePanel.Inspection(host);
        art.setContentDescription("Inspect "+card.get("name")+" card");
        try(InputStream in=host.getAssets().open(card.get("image").toString())){art.setImageBitmap(BitmapFactory.decodeStream(in));}
        catch(IOException e){throw new IllegalStateException(e);}
        Runnable enlarge=()->menus.displayCard(card,false);
        art.setOnClickListener(v->enlarge.run());LinearLayout.LayoutParams fill=new LinearLayout.LayoutParams(MATCH,0,1);
        fill.setMargins(0,dp(6),0,dp(4));inspection.addView(art,fill);
        LinearLayout.LayoutParams viewKey=new LinearLayout.LayoutParams(dp(155),dp(48));
        viewKey.gravity=Gravity.CENTER_HORIZONTAL;
        inspection.addView(button("View Card",enlarge),viewKey);
        for(PyObject system:host.read("systems",id).asList()){
            String number=system.get("number").toString(),systemName=system.get("name").toString();
            PyObject current=unit.get("remote_weapon_hp").asMap().get(PyObject.fromJava(number));
            LinearLayout row=line(inspection);
            Button view=button(systemName,()->menus.displayCard(system,false));
            view.setContentDescription("Inspect "+systemName+" system card");row.addView(view,weighted(1,dp(48)));
            Button action=button("",()->{
                if(!launchSystems.remove(number))launchSystems.add(number);
                draftChanged();
            });
            row.addView(action,dp(122),dp(48));
            systemReadouts.add(()->{
                boolean inPlay=deployed && current!=null,queued=launchSystems.contains(number);
                action.setText(inPlay?"HP "+current+"/"+system.get("hp"):queued?"Undo launch":editable?"Deploy RWS":"In supply");
                action.setEnabled(editable && !inPlay && (queued || deployed && hp.positive()));
            });
        }
    }
    private void buildState(LinearLayout section){
        int max=card.get("hp").toInt();
        hp=counter(section,"HP","hp","hp",max,Math.min(24,max),0xffff5b86);
        energy=counter(section,"Energy","energy","energy",Integer.MAX_VALUE,10,0xfff1d36a);
        section.addView(legend("STATUS EFFECTS"));
        LinearLayout row=line(section);row.setBaselineAligned(false);
        row.setLayoutParams(new LinearLayout.LayoutParams(MATCH,WRAP,1));
        for(int i=0;i<conditions.length;i++){
            String status=CONDITIONS[i];CheckBox box=new CheckBox(host);conditions[i]=box;
            box.setButtonDrawable((Drawable)null);box.setGravity(Gravity.CENTER);box.setTypeface(ConsoleSkin.font(host));
            box.setText(status);box.setTextSize(13);box.setTextColor(ConsoleSkin.INK);
            Drawable icon=icon(CONDITION_ART[i],32);box.setCompoundDrawables(null,icon,null,null);
            box.setBackgroundTintList(null);
            box.setIncludeFontPadding(false);box.setCompoundDrawablePadding(dp(2));
            centerToken(box,32);
            box.setChecked(unit.get("statuses").asList().contains(PyObject.fromJava(status)));
            Runnable paint=()->{
                boolean on=box.isChecked();
                icon.setAlpha(on?255:86);
                tile(box,on?ConsoleSkin.AMBER:0,false);
                box.setEnabled(editable && (deployed || on));
            };
            paint.run();
            box.setOnCheckedChangeListener((v,on)->{paint.run();draftChanged();});
            box.setMinHeight(dp(74));
            row.addView(box,weighted(1,MATCH));
        }
    }

    private TextView legend(String label){
        TextView title=ConsoleSkin.title(host,label,11);
        title.setTypeface(Typeface.MONOSPACE);title.setTextColor(0xffc9cfcb);
        title.setPadding(0,dp(6),0,dp(4));
        return title;
    }

    private void centerToken(Button button,int symbolDp){
        // Keep the wrap-content pass independent of the previous centering inset.
        // The weighted row supplies the final exact height.
        button.setMaxHeight(dp(UPGRADE_TILE_HEIGHT_DP));
        button.setIncludeFontPadding(false);
        button.setCompoundDrawablePadding(dp(3));
        button.setGravity(Gravity.TOP|Gravity.CENTER_HORIZONTAL);
        button.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,or,ob)->{
            int space=b-t-dp(symbolDp+3)-button.getLineHeight()*Math.max(1,button.getLineCount());
            int inset=Math.max(dp(4),space/2);
            if(button.getPaddingTop()!=inset)button.setPadding(dp(2),inset,dp(2),dp(4));
        });
    }

    private void tile(Button b,int accent,boolean recessed){
        boolean lit=accent!=0;
        int top=lit?0xff121818:recessed?0xff141a1b:0xff414d4e;
        int bottom=lit && accent!=ConsoleSkin.AMBER?0xff233936:recessed || lit?ConsoleSkin.WELL:0xff30383a;
        int rim=lit?accent:recessed?0xff101516:ConsoleSkin.EDGE;
        android.graphics.drawable.StateListDrawable states=new android.graphics.drawable.StateListDrawable();
        states.addState(new int[]{android.R.attr.state_pressed},ConsoleSkin.plate(host,bottom,top,ConsoleSkin.AMBER));
        states.addState(new int[]{android.R.attr.state_focused},ConsoleSkin.plate(host,top,bottom,0xffd1edff));
        states.addState(new int[0],ConsoleSkin.plate(host,top,bottom,rim));
        android.graphics.drawable.GradientDrawable lamp=new android.graphics.drawable.GradientDrawable();
        lamp.setShape(android.graphics.drawable.GradientDrawable.OVAL);
        lamp.setColor(lit?accent:0xff101617);
        lamp.setStroke(dp(1),0xff364140);
        android.graphics.drawable.LayerDrawable face=new android.graphics.drawable.LayerDrawable(new Drawable[]{states,lamp});
        face.setLayerGravity(1,Gravity.END|Gravity.TOP);
        face.setLayerSize(1,dp(8),dp(8));
        face.setLayerInset(1,0,dp(6),dp(6),0);
        b.setBackground(new android.graphics.drawable.InsetDrawable(face,dp(2)));
        b.setTextColor(lit?accent:recessed?0xffaab3af:ConsoleSkin.INK);
    }
    private void deployment(boolean next){
        deployed=next;if(!next)launchSystems.clear();
        for(CheckBox box:conditions) box.setEnabled(editable && (deployed || box.isChecked()));
        deploymentLabel.setText(deployed?"●  DEPLOYED":"●  RESERVE");
        deploymentLabel.setTextColor(deployed?0xffb2d98a:ConsoleSkin.AMBER);
        deploy.setText(deployed?"Return to Reserve":"Deploy");
        if(deployed)ConsoleSkin.finish(deploy,0xff425053,0xff303a3c,ConsoleSkin.EDGE,ConsoleSkin.INK);
        else CardPanel.key(deploy,true);
        deploy.setEnabled(editable);
        draftChanged();
    }
    static Drawable upgradeIcon(TabletActivity host,String name){
        // Give both compound drawables and ImageButtons exactly the same artwork bounds.
        int size=host.dp(34);
        android.graphics.drawable.LayerDrawable token=new android.graphics.drawable.LayerDrawable(
                new Drawable[]{ConsoleSkin.art(host,"unit-tokens/"+name+".png")});
        token.setLayerSize(0,size,size);token.setLayerGravity(0,Gravity.CENTER);
        token.setBounds(0,0,size,size);
        return token;
    }
    private Drawable icon(String name,int size){
        Drawable d=ConsoleSkin.art(host,"unit-tokens/"+name+".png");d.setBounds(0,0,dp(size),dp(size));return d;
    }
    private BayCounter counter(LinearLayout parent,String label,String asset,String key,int max,int pips,int color){
        BayCounter c=new BayCounter(host,label,asset,unit.get(key).toInt(),max,pips,color,editable,this::draftChanged);
        LinearLayout.LayoutParams box=separated();
        if(pips>0)box.weight=1;
        parent.addView(c,box);
        return c;
    }
    private void buildUpgrades(LinearLayout section){
        TextView shields=legend(editable?"SHIELDS   Tap to cycle · Empty → Active → Inactive":"SHIELDS");
        shields.setGravity(Gravity.START);
        section.addView(shields);
        LinearLayout row=line(section);
        row.setLayoutParams(new LinearLayout.LayoutParams(MATCH,WRAP,1));
        List<PyObject> slots=unit.get("shields").asList();
        for(int i=0;i<shield.length;i++){
            final int slot=i;
            shield[i]=java.util.Arrays.asList(SHIELDS).indexOf(slots.get(i).toString());
            Button b=ConsoleSkin.button(host);b.setTextSize(12);centerToken(b,34);b.setEnabled(editable);
            Runnable paint=()->{
                int state=shield[slot];Drawable d=upgradeIcon(host,"shields-upgrade");
                if(state==0)d.setAlpha(65);
                else if(state==2)d.setColorFilter(new android.graphics.ColorMatrixColorFilter(new float[]{
                        .40f,.38f,.12f,0,26, .18f,.25f,.07f,0,12, .14f,.20f,.06f,0,12, 0,0,0,1,0}));
                tile(b,state==1?ConsoleSkin.TEAM[0]:state==2?ConsoleSkin.AMBER:0,true);
                b.setCompoundDrawables(null,d,null,null);b.setText((slot+1)+" "+SHIELD_LABELS[state]);
                b.setContentDescription("Shield "+(slot+1)+" "+SHIELD_LABELS[state]);
            };
            paintShields[i]=paint;
            paint.run();b.setOnClickListener(v->{shield[slot]=(shield[slot]+1)%3;paint.run();draftChanged();});
            b.setMinHeight(dp(UPGRADE_TILE_HEIGHT_DP));
            row.addView(b,weighted(1,MATCH));
        }
        List<PyObject> extra=unit.get("extra_shields").asList();
        if(extra.get(0).toInt()+extra.get(1).toInt()>0){
            keepOld=new CheckBox(host);keepOld.setText("Keep older Shields (+"+extra.get(0)+" active, +"+extra.get(1)+" inactive)");
            keepOld.setChecked(true);keepOld.setEnabled(editable);section.addView(keepOld);
            keepOld.setOnCheckedChangeListener((v,on)->draftChanged());
        }
        LinearLayout counters=new LinearLayout(host);counters.setGravity(Gravity.CENTER_VERTICAL);
        section.addView(counters,new LinearLayout.LayoutParams(MATCH,WRAP,1));
        LinearLayout left=column(),right=column();counters.addView(left,weighted(1,WRAP));counters.addView(right,weighted(1,WRAP));
        for(LinearLayout group:new LinearLayout[]{left,right}){
            group.setBackground(new android.graphics.drawable.InsetDrawable(
                    ConsoleSkin.plate(host,0xff30393a,ConsoleSkin.PANEL,ConsoleSkin.EDGE),dp(2)));
            group.setPadding(dp(5),dp(2),dp(5),dp(5));
        }
        strength=counter(left,"Strength","strength-upgrade","strength",Integer.MAX_VALUE,0,0);
        speed=counter(right,"Speed","speed-upgrade","speed",Integer.MAX_VALUE,0,0);
    }
    private JSONObject fields(boolean validate){
        try{
            JSONArray statuses=new JSONArray(),tokens=new JSONArray(),timeline=new JSONArray();
            for(int i=0;i<conditions.length;i++)if(conditions[i].isChecked())statuses.put(CONDITIONS[i]);
            for(int i:shield)tokens.put(SHIELDS[i]);for(int n:schedule.values())timeline.put(n);
            JSONObject upgrades=new JSONObject().put("strength",validate?strength.value():strength.raw()).put("speed",validate?speed.value():speed.raw());
            return new JSONObject().put("hp",validate?hp.value():hp.raw()).put("energy",validate?energy.value():energy.raw())
                    .put("upgrades",upgrades).put("deployed",deployed).put("statuses",statuses).put("shield_slots",tokens)
                    .put("launch_systems",new JSONArray(launchSystems)).put("keep_extra_shields",keepOld==null||keepOld.isChecked()).put("timeline",timeline).put("note",note.getText().toString());
        }catch(JSONException e){throw new IllegalStateException(e);}
    }
    android.os.Bundle draft(){
        android.os.Bundle state=new android.os.Bundle();
        state.putString("fields",snapshot());state.putInt("scroll",scroll.getScrollY());return state;
    }
    void restore(android.os.Bundle state){
        if(state==null)return;
        try{
            JSONObject data=new JSONObject(state.getString("fields"));
            hp.restore(data.getString("hp"));energy.restore(data.getString("energy"));
            JSONObject up=data.getJSONObject("upgrades");strength.restore(up.getString("strength"));speed.restore(up.getString("speed"));
            deployment(data.getBoolean("deployed"));
            JSONArray active=data.getJSONArray("statuses"),tokens=data.getJSONArray("shield_slots");
            for(int i=0;i<conditions.length;i++){
                boolean on=false;for(int n=0;n<active.length();n++)on|=CONDITIONS[i].equals(active.getString(n));
                conditions[i].setChecked(on);
            }
            for(int i=0;i<shield.length;i++){
                shield[i]=java.util.Arrays.asList(SHIELDS).indexOf(tokens.getString(i));paintShields[i].run();
            }
            if(keepOld!=null)keepOld.setChecked(data.getBoolean("keep_extra_shields"));
            JSONArray systems=data.getJSONArray("launch_systems");
            for(int i=0;i<systems.length();i++)launchSystems.add(systems.getString(i));
            JSONArray to=data.getJSONArray("timeline");schedule.restore(to.getInt(0),to.getInt(1),to.getInt(2));
            note.setText(data.getString("note"));draftChanged();
            scroll.post(()->scroll.scrollTo(0,state.getInt("scroll")));
        }catch(JSONException e){throw new IllegalStateException(e);}
    }
    @Override public void show(){super.show();TabletDisplay.apply(host,getWindow());}
    private String snapshot(){return fields(false).toString();}
    private void draftChanged(){
        if(original==null)return;
        for(Runnable paint:systemReadouts)paint.run();
        int[] destination=schedule.values();
        summary.setText(String.format(Locale.ROOT,"PHASE %02d  /  ROUND %02d  /  STACK %02d",
                destination[0],destination[1],destination[2]));
        boolean dirty=!original.equals(snapshot());notice.setTextColor(dirty?ConsoleSkin.AMBER:0xffcdddbd);
        boolean fueled=!wasDeployed && deployed && unit.get("fueled").toBoolean();
        notice.setText("●  "+(!editable?"Match complete · Read-only":fueled?"Fueled · +1 Energy on save":
                dirty?"Unsaved unit changes":"Unit state loaded"));
    }
    private void save(){
        if(!editable)return;
        try{
            if(!host.save("service",id,fields(true).toString()))return;
            dismiss();if(deployed && !wasDeployed)host.deploymentEffect();
        }catch(IllegalArgumentException e){notice.setTextColor(ConsoleSkin.AMBER);notice.setText(e.getMessage());}
    }
    private void leave(){
        if(!editable || original.equals(snapshot())){dismiss();return;}
        ConsoleSkin.dialog(host).setTitle("Unsaved unit changes").setMessage("Save this unit before leaving Service Bay?")
                .setPositiveButton("Save unit",(d,w)->save()).setNegativeButton("Discard",(d,w)->dismiss())
                .setNeutralButton("Keep editing",null).show();
    }
    @Override public void onBackPressed(){leave();}
}
