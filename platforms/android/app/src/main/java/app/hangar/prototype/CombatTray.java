package app.hangar.prototype;

import android.app.Dialog;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.*;
import com.chaquo.python.PyObject;
import java.util.ArrayList;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

final class CombatTray {
    private final TabletActivity host;
    CombatTray(TabletActivity host) { this.host=host; }

    void freeRoll() { open("Dice tray",null,3,0); }

    private static final class Attack {
        final int attacker, target;
        final PyObject weapon;
        final boolean disarmed;
        Attack(int attacker,int target,PyObject weapon,boolean disarmed) {
            this.attacker=attacker; this.target=target; this.weapon=weapon; this.disarmed=disarmed;
        }
    }

    private JSONArray targetIds(List<CheckBox> targets) {
        JSONArray ids = new JSONArray();
        for (CheckBox b : targets) if (b.isChecked()) ids.put((int)b.getTag());
        return ids;
    }

    private RadioButton option(RadioGroup group, String title) {
        RadioButton button = new RadioButton(host);
        button.setId(View.generateViewId());
        button.setText(title);
        button.setMinHeight(host.dp(48));
        group.addView(button, new RadioGroup.LayoutParams(0, -2, 1));
        return button;
    }

    void attack(int index) {
        String pending=host.read("pending").toString();
        if (!pending.isEmpty()) { resume(pending); return; }
        int attacker=host.selectedId();
        List<PyObject> weapons=host.read("attacks",attacker).asList();
        List<PyObject> foes=new ArrayList<>();
        for (PyObject u:host.match().get("units").asList())
            if (u.get("player").toInt()!=host.owner() && u.get("operational").toBoolean()) foes.add(u);
        if (!host.unit().get("operational").toBoolean() || weapons.isEmpty()) {
            Toast.makeText(host,"Deploy an attacker first.",Toast.LENGTH_LONG).show();
            return;
        }
        String[] names=new String[weapons.size()];
        for (int i=0;i<weapons.size();i++) {
            PyObject w=weapons.get(i);
            names[i]=w.get("name")+" · TL "+w.get("timeline")+" · Range "+w.get("range")+" · STR "+w.get("strength");
        }
        ConsoleForm f=new ConsoleForm(host);
        Spinner weapon=f.choices("Weapon",names,index);
        TextView details=f.label("");
        TextView hint=f.label("");
        List<CheckBox> targets=new ArrayList<>();
        int side=1-host.owner();
        for(int i=0;i<foes.size();i++){
            PyObject unit=foes.get(i);
            CheckBox candidate=new CheckBox(host);
            candidate.setTag(unit.get("id").toInt());
            candidate.setTypeface(ConsoleSkin.font(host));candidate.setText(host.playerName(side)+" · "+unit.get("label"));
            candidate.setTextColor(ConsoleSkin.TEAM[side]);candidate.setMinHeight(host.dp(54));
            android.graphics.drawable.Drawable portrait=ConsoleSkin.portrait(host,unit);
            portrait.setBounds(0,0,host.dp(48),host.dp(36));candidate.setCompoundDrawables(portrait,null,null,null);
            candidate.setCompoundDrawablePadding(host.dp(8));
            targets.add(candidate);f.body.addView(candidate);
        }
        CheckBox garrison=new CheckBox(host);
        garrison.setTag(0);
        garrison.setText("Enemy Garrison · 1 HP · 2 VP");garrison.setTextColor(ConsoleSkin.TEAM[side]);
        garrison.setMinHeight(host.dp(54));targets.add(garrison);f.body.addView(garrison);
        int energy=host.unit().get("energy").toInt();
        boolean disarmed=host.unit().get("statuses").asList().stream().anyMatch(s->s.toString().equals("Disarm"));
        targets.get(0).setChecked(foes.size()<=1 || weapons.get(index).get("target_limit").toInt()==1);
        TextView objective = f.label("Entrenched · On or adjacent to an Objective?");
        RadioGroup answer = new RadioGroup(host);
        answer.setOrientation(RadioGroup.HORIZONTAL);
        f.body.addView(answer);
        option(answer, "No");
        RadioButton entrenched = option(answer, "Yes  +2 STR");
        CheckBox spend = new CheckBox(host);
        spend.setMinHeight(host.dp(52));
        spend.setEnabled(energy > 0);
        f.body.addView(spend);
        int strength=host.unit().get("strength").toInt();
        EditText upgrades=f.number("Strength upgrades",strength,0,Integer.MAX_VALUE);
        EditText modifier=f.number("Other strength modifier",0,-60,60);
        int[] previous = {index};
        EditText accuracy=f.number("Accuracy modifier",weapons.get(index).get("accuracy").toInt(),-99,99);
        TextView pool = f.label("");
        pool.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        Runnable refresh=()->{
            PyObject chosen=weapons.get(weapon.getSelectedItemPosition());
            int current = weapon.getSelectedItemPosition();
            if (previous[0] != current) {
                int oldAcc = weapons.get(previous[0]).get("accuracy").toInt();
                int newAcc = chosen.get("accuracy").toInt();
                if (oldAcc != newAcc) {
                    int manual = 0;
                    try { manual = Integer.parseInt(accuracy.getText().toString()) - oldAcc; }
                    catch (NumberFormatException ignored) { }
                    accuracy.setText(String.valueOf(manual + newAcc));
                }
                previous[0] = current;
                spend.setChecked(false);
            }
            details.setText(chosen.get("details").toString());
            int visibility = chosen.get("objective_check").toBoolean() ? View.VISIBLE : View.GONE;
            objective.setVisibility(visibility);
            answer.setVisibility(visibility);
            String prompt = chosen.get("energy_prompt").toString();
            spend.setVisibility(prompt.isEmpty() ? View.GONE : View.VISIBLE);
            spend.setText("Spend 1 Energy · " + prompt + (energy == 0 ? " (none available)" : ""));
            int limit=chosen.get("target_limit").toInt();
            boolean unavailable=limit==2 && energy==0;
            if(unavailable) limit=1;
            int selected=0;
            for(CheckBox b:targets) if(b.isChecked()) {
                if(selected==limit)b.setChecked(false);else selected++;
            }
            for(CheckBox b:targets)b.setEnabled(limit==1 || selected<limit || b.isChecked());
            hint.setText(unavailable?"Saturated Fire requires 1 Energy for a second enemy."
                    :chosen.get("targeting_hint").toString()+"  ·  "+selected+" selected");
            if (spend.isChecked() && chosen.get("energy_option").toString().equals("long_range"))
                hint.setText("Long Range Assault · Choose one enemy within Range 7. Ignore line of sight.");
            PyObject bonus = host.read("attack_modifiers", attacker, targetIds(targets).toString(),
                    chosen.get("name").toString(), entrenched.isChecked(), spend.isChecked());
            try {
                long count = (long)chosen.get("strength").toInt() + bonus.get("strength").toInt()
                        + Integer.parseInt(upgrades.getText().toString()) + Integer.parseInt(modifier.getText().toString());
                String note = bonus.get("summary").toString();
                pool.setText("Pool · " + count + " D10" + (note.isEmpty() ? "" : "  ·  " + note));
            } catch (NumberFormatException ignored) { pool.setText("Check Strength modifiers."); }
        };
        for(CheckBox b:targets)b.setOnClickListener(v->{
            int limit=weapons.get(weapon.getSelectedItemPosition()).get("target_limit").toInt();
            if(limit==1 || (limit==2 && energy==0))
                for(CheckBox other:targets)other.setChecked(other==b);
            refresh.run();
        });
        weapon.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onItemSelected(AdapterView<?> p,android.view.View v,int i,long id){refresh.run();}
            public void onNothingSelected(AdapterView<?> p){}
        });
        answer.setOnCheckedChangeListener((group, id) -> refresh.run());
        spend.setOnClickListener(v -> refresh.run());
        android.text.TextWatcher update = new android.text.TextWatcher() {
            public void beforeTextChanged(CharSequence s, int start, int count, int after) { }
            public void onTextChanged(CharSequence s, int start, int before, int count) { }
            public void afterTextChanged(android.text.Editable s) { refresh.run(); }
        };
        upgrades.addTextChangedListener(update);
        modifier.addTextChangedListener(update);
        refresh.run();
        f.label("Declaring pays the weapon TL now. Undo takes back the whole attack.");
        f.show("Weapon attack","Declare & roll",() -> {
            PyObject w=weapons.get(weapon.getSelectedItemPosition());
            JSONArray ids=targetIds(targets);
            if (w.get("objective_check").toBoolean() && answer.getCheckedRadioButtonId() == View.NO_ID)
                throw new IllegalArgumentException("Confirm whether Guntank is on or adjacent to an Objective.");
            boolean near = entrenched.isChecked(), pay = spend.isChecked();
            if(ids.length()==0)throw new IllegalArgumentException("Choose at least one target.");
            long count=(long)w.get("strength").toInt()+f.value(upgrades,0,Integer.MAX_VALUE)+f.value(modifier,-60,60);
            PyObject bonus = host.read("attack_modifiers",attacker,ids.toString(),w.get("name").toString(),near,pay);
            long total = count + bonus.get("strength").toInt();
            if (total<0 || total>60) throw new IllegalArgumentException("Choose modifiers that give 0–60 dice.");
            int shared=f.value(accuracy,-99,99);
            String name=w.get("name").toString();
            if(disarmed && ids.length()>1){
                ConsoleForm offsets=new ConsoleForm(host);
                offsets.label("Disarm rerolls each die that hits any selected enemy once.");
                List<EditText> inputs=new ArrayList<>();
                for(CheckBox b:targets)if(b.isChecked())inputs.add(offsets.number(b.getText()+" · Terrain ACC",0,-99,99));
                offsets.show("Terrain Accuracy","Declare & roll",()->{
                    if(!declare(attacker,ids,name,(int)count,shared,fields(offsets,inputs),near,pay))return false;
                    f.dismiss();
                    return true;
                });
                return false;
            }
            JSONArray zero=new JSONArray();
            for(int i=0;i<ids.length();i++)zero.put(0);
            return declare(attacker,ids,name,(int)count,shared,zero.toString(),near,pay);
        });
    }

    private boolean declare(int actor,JSONArray ids,String name,int count,int accuracy,String terrain,boolean entrenched,boolean spend) {
        if(!host.save("declare_targets",actor,ids.toString(),name,count,accuracy,terrain,entrenched,spend))return false;
        resume(host.read("pending").toString());
        return true;
    }

    private String fields(ConsoleForm form,List<EditText> inputs){
        JSONArray result=new JSONArray();
        for(EditText field:inputs)result.put(form.value(field,-99,99));
        return result.toString();
    }

    private void resume(String saved) {
        try {
            JSONObject p=new JSONObject(saved);
            int id=p.getInt("attacker"), target=p.getInt("target");
            PyObject weapon=host.read("weapon",id,p.getString("weapon"));
            Attack a=new Attack(id,target,weapon,p.getBoolean("disarmed"));
            String label=target==0?"Enemy Garrison":host.read("unit",target).get("label").toString();
            if(p.has("targets"))label=p.getJSONArray("targets").length()+" targets";
            open(weapon.get("name")+" → "+label,a,p.getInt("count"),p.getInt("accuracy"));
        } catch(JSONException e) { throw new IllegalStateException("Invalid saved attack",e); }
    }

    private void open(String title, Attack attack, int count, int accuracy) {
        WebView tray=new WebView(host);
        tray.setBackgroundColor(ConsoleSkin.WELL);
        tray.getSettings().setJavaScriptEnabled(true);
        tray.getSettings().setBlockNetworkLoads(true);
        tray.getSettings().setAllowContentAccess(false);
        tray.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view,WebResourceRequest request) { return true; }
        });
        Dialog dialog=new Dialog(host,android.R.style.Theme_Material_NoActionBar);
        LinearLayout page=new LinearLayout(host);
        page.setOrientation(LinearLayout.VERTICAL);page.setFitsSystemWindows(true);
        page.setFocusableInTouchMode(true);ConsoleSkin.background(page);
        LinearLayout header=new LinearLayout(host);header.setGravity(Gravity.CENTER_VERTICAL);
        ConsoleSkin.panel(header,ConsoleSkin.PANEL);page.addView(header,-1,host.dp(52));
        TextView label=ConsoleSkin.title(host,title,20);
        label.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);label.setPadding(host.dp(14),0,host.dp(8),0);
        header.addView(label,new LinearLayout.LayoutParams(0,-1,1));
        Button close=ConsoleSkin.button(host);close.setText("Close");close.setOnClickListener(v->dialog.dismiss());
        header.addView(close,host.dp(96),host.dp(48));
        Button resolve=ConsoleSkin.button(host);
        if(attack!=null){
            resolve.setText("Resolve damage");ConsoleSkin.primary(resolve);header.addView(resolve,host.dp(144),host.dp(48));
        }
        page.addView(tray,new LinearLayout.LayoutParams(-1,0,1));
        dialog.setContentView(page);
        dialog.getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE|WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN);
        if (attack!=null) {
            tray.addJavascriptInterface(new Object() {
                @JavascriptInterface public void reflexes(String indices,int accuracy,String values) {
                    host.runOnUiThread(() -> {
                        if (!dialog.isShowing()) return;
                        if (host.save("use_reflexes",indices,accuracy,values)) {
                            String saved = JSONObject.quote(host.read("pending").toString());
                            tray.evaluateJavascript("reflexesSaved("+saved+")",null);
                        } else dialog.dismiss();
                    });
                }
                @JavascriptInterface public void settled(String values,int accuracy,boolean mandatory,String destroy) {
                    host.runOnUiThread(() -> {
                        if (!dialog.isShowing()) return;
                        if (host.save("settle_roll",values,accuracy,mandatory,destroy)) {
                            String saved = JSONObject.quote(host.read("pending").toString());
                            tray.evaluateJavascript("rollSaved("+mandatory+","+saved+")",null);
                        } else dialog.dismiss();
                    });
                }
            },"RollHost");
        }
        dialog.setOnDismissListener(d -> {
            tray.removeJavascriptInterface("RollHost");
            if (tray.getParent()!=null) ((ViewGroup)tray.getParent()).removeView(tray);
            tray.destroy();
        });
        dialog.show();
        TabletDisplay.apply(host,dialog.getWindow());
        if (attack!=null) resolve.setOnClickListener(v ->
                tray.evaluateJavascript("snapshot()",json -> {
                    if (!dialog.isShowing()) return;
                    if (json==null || json.equals("null")) {
                        Toast.makeText(host,"Finish the roll and resolve any pending Disarm first.",Toast.LENGTH_LONG).show();
                        return;
                    }
                    try { damage(attack,new JSONObject(json),dialog); }
                    catch (JSONException e) { Toast.makeText(host,"Unable to read this roll.",Toast.LENGTH_SHORT).show(); }
                }));
        String query=attack==null ? "" : "?attack=1&count="+count+"&accuracy="+accuracy+"&saved="+android.net.Uri.encode(host.read("pending").toString());
        tray.loadUrl("file:///android_asset/dice.html"+query);
    }

    private boolean finishDamage(Attack a,Dialog tray,String values,int accuracy,int delta,boolean lethal,boolean escape,String destroy) {
        if (!tray.isShowing() || !host.save("finish_attack",a.attacker,a.target,values,accuracy,delta,
                a.weapon.get("name").toString(),escape,destroy)) return false;
        tray.dismiss();
        if (escape) host.escaped(a.target);
        else if (lethal && a.target==0) host.garrisonDefeated(a.attacker);
        else if (lethal) host.unitDefeated(a.target);
        return true;
    }

    private void reviewGroup(Attack attack,JSONObject pending,JSONObject roll,Dialog tray) throws JSONException {
        ConsoleForm f=new ConsoleForm(host);
        JSONArray ids=pending.getJSONArray("targets"), offsets=pending.getJSONArray("terrain");
        List<EditText> terrain=new ArrayList<>(), modifiers=new ArrayList<>();
        List<TextView> summaries=new ArrayList<>();
        f.label(attack.weapon.get("name")+" · TL paid once · Shared Accuracy "+roll.getInt("accuracy"));
        for(int i=0;i<ids.length();i++){
            int id=ids.getInt(i);
            TextView title=f.label(id==0?"Enemy Garrison":host.read("unit",id).get("label").toString());
            title.setTextColor(ConsoleSkin.AMBER);title.setPadding(0,host.dp(16),0,0);
            if(attack.disarmed)f.label("Terrain Accuracy (locked) "+offsets.getInt(i));
            else terrain.add(f.number("Terrain Accuracy",offsets.getInt(i),-99,99));
            modifiers.add(f.number("Damage modifier",0,-99,99));
            summaries.add(f.label(""));
        }
        String saved=roll.toString();
        Runnable refresh=()->{
            try {
                String accuracy=attack.disarmed?offsets.toString():fields(f,terrain);
                List<PyObject> rows=host.read("preview_group",saved,accuracy,fields(f,modifiers)).asList();
                for(int i=0;i<rows.size();i++)summaries.get(i).setText(rows.get(i).get("summary").toString());
            } catch(IllegalArgumentException | com.chaquo.python.PyException e) {
                for(TextView t:summaries)t.setText("Check adjustments before applying damage.");
            }
        };
        android.text.TextWatcher watcher=new android.text.TextWatcher(){
            public void beforeTextChanged(CharSequence s,int st,int c,int a){}
            public void onTextChanged(CharSequence s,int st,int before,int count){refresh.run();}
            public void afterTextChanged(android.text.Editable s){}
        };
        for(EditText field:terrain)field.addTextChangedListener(watcher);
        for(EditText field:modifiers)field.addTextChangedListener(watcher);
        refresh.run();
        f.show("Review targets","Apply all",()->{
            String accuracy=attack.disarmed?offsets.toString():fields(f,terrain);
            String damage=fields(f,modifiers);
            List<PyObject> rows;
            try { rows=host.read("preview_group",saved,accuracy,damage).asList(); }
            catch(com.chaquo.python.PyException e){throw new IllegalArgumentException(e.getMessage());}
            for(PyObject row:rows)if(row.get("can_escape").toBoolean()){
                host.askEscape(row.get("target_id").toInt(),escape->{
                    if(finishGroup(attack,tray,rows,saved,accuracy,damage,escape))f.dismiss();
                });
                return false;
            }
            return finishGroup(attack,tray,rows,saved,accuracy,damage,false);
        });
    }

    private boolean finishGroup(Attack attack,Dialog tray,List<PyObject> rows,String roll,
                                String terrain,String damage,boolean escape){
        if(!tray.isShowing() || !host.save("finish_group",roll,terrain,damage,escape))return false;
        tray.dismiss();
        boolean garrison=false;
        int defeated=0;
        for(PyObject row:rows)if(row.get("lethal").toBoolean()){
            int id=row.get("target_id").toInt();
            if(escape && row.get("can_escape").toBoolean())host.escaped(id);
            else if(id==0)garrison=true;
            else defeated=id;
        }
        if(defeated!=0)host.unitDefeated(defeated);
        else if(garrison)host.garrisonDefeated(attack.attacker);
        return true;
    }

    private void damage(Attack a,JSONObject roll,Dialog tray) throws JSONException {
        JSONObject pending=new JSONObject(host.read("pending").toString());
        if(pending.has("targets")){
            reviewGroup(a,pending,roll,tray);
            return;
        }
        String destroy=roll.optString("destroy","");
        JSONObject choices=pending.getJSONObject("destroy_choices");
        if (choices.length()>0 && !choices.has(destroy)) {
            Toast.makeText(host,"Choose one upgrade to destroy.",Toast.LENGTH_SHORT).show();
            return;
        }
        String values=roll.getJSONArray("values").toString();
        int accuracy=roll.getInt("accuracy");
        ConsoleForm f=new ConsoleForm(host);
        PyObject target=a.target==0?null:host.read("unit",a.target);
        String name=a.weapon.get("name").toString();
        int bonus=host.read("roll_bonus",a.attacker,name,values).toInt();
        int hits=host.read("attack_hits",values,accuracy,host.read("unit",a.attacker).get("card").get("number").toString()).toInt();
        f.label(a.weapon.get("name")+" · TL paid "+a.weapon.get("timeline")+" · "+hits+" hits on "+(target==null?"Enemy Garrison":target.get("label"))+(bonus>0?" · Critical damage +"+bonus:""));
        if (!destroy.isEmpty()) f.label("Destroy one · "+choices.getString(destroy));
        if (!pending.getString("effect_note").isEmpty()) f.label(pending.getString("effect_note"));
        EditText modifier=f.number("Damage modifier",0,-99,99);
        TextView preview=f.label("");
        Runnable update=()-> {
            try {
                int delta=Integer.parseInt(modifier.getText().toString());
                if (delta < -99 || delta > 99) {preview.setText("Enter a modifier from −99 to +99."); return;}
                JSONObject p=new JSONObject(host.read("damage_preview",a.target,hits,delta,bonus,destroy).toString());
                preview.setText("Fracture +"+p.getInt("fracture")+"  ·  Shields block "+p.getInt("shields")
                        +"  ·  "+p.getInt("hp_loss")+" damage\n"+(p.getBoolean("defeat")?(target==null?"Remove Garrison · +2 VP":target.get("defeat_summary").toString()):p.getInt("remaining")+" HP remaining"));
            } catch (NumberFormatException|JSONException e) {preview.setText("Enter a whole damage modifier.");}
        };
        modifier.addTextChangedListener(new android.text.TextWatcher() {
            public void beforeTextChanged(CharSequence s,int st,int c,int a){}
            public void onTextChanged(CharSequence s,int st,int before,int count){update.run();}
            public void afterTextChanged(android.text.Editable s){}
        });
        update.run();
        f.show("Apply combat damage","Apply damage",() -> {
            if (!tray.isShowing()) return true;
            int delta=f.value(modifier,-99,99);
            boolean defeated;
            try {
                defeated=new JSONObject(host.read("damage_preview",a.target,hits,delta,bonus,destroy).toString()).getBoolean("defeat");
            } catch(JSONException e) { throw new IllegalStateException(e); }
            if (defeated && target!=null && target.get("can_escape").toBoolean()) {
                host.askEscape(a.target,escape->{
                    if (finishDamage(a,tray,values,accuracy,delta,true,escape,destroy)) f.dismiss();
                });
                return false;
            }
            return finishDamage(a,tray,values,accuracy,delta,defeated,false,destroy);
        });
    }
}
