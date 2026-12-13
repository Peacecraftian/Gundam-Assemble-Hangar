package app.hangar.prototype;

import android.view.View;
import android.widget.*;
import com.chaquo.python.PyException;
import com.chaquo.python.PyObject;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.json.JSONArray;

/** Non-combat resolution uses the same Python plan as the desktop dialog. */
final class AbilityForm {
    private final TabletActivity host;
    private final int actor;
    private final String name;
    private final PyObject plan;
    private final ConsoleForm form;
    private final List<CheckBox> targets = new ArrayList<>();
    private final TextView question, preview;
    private final RadioGroup range;
    private final EditText custom;
    private int dealer;
    private int near = -1;

    static void open(TabletActivity host) {
        int actor = host.selectedId();
        List<PyObject> abilities = host.read("ability_names", actor).asList();
        String[] names = new String[abilities.size()];
        for (int i=0; i<names.length; i++) names[i]=abilities.get(i).toString();
        if (names.length == 1) new AbilityForm(host, actor, names[0]);
        else ConsoleSkin.dialog(host).setTitle("Unit ability · "+host.unit().get("label"))
            .setItems(names, (d,i) -> new AbilityForm(host, actor, names[i]))
            .setNegativeButton("Cancel", null).show();
    }

    private AbilityForm(TabletActivity host, int actor, String name) {
        this.host=host;
        this.actor=actor;
        this.name=name;
        plan=host.read("ability_plan",actor,name);
        PyObject ability=plan.get("ability");
        form=new ConsoleForm(host);
        if (plan.get("repair").toBoolean()) {
            question=null;
            range=null;
            custom=null;
            form.label(plan.get("description").toString());
            form.label(ability.get("hint")+" Check range on the table before applying.");
            form.label("ALLY TO REPAIR");
            addTargets(false, true);
            preview=form.label("");
            form.show(name,"Apply repair",() -> host.save("ability_repair",actor,repairKey()));
            updateRepair();
            return;
        }
        boolean relay=ability.get("relay").toBoolean();
        boolean multi=ability.get("multiple").toBoolean();
        int amount=ability.get("amount").toInt();
        form.label(ability.get("hint").toString());
        form.label((amount==0 ? "" : amount+" damage · ")+ability.get("energy")+" Energy · No TL cost · No Fracture");
        custom=amount==0 ? form.number("Base damage",1,1,99) : null;

        dealer=actor;
        if (relay) {
            List<PyObject> allies=plan.get("dealers").asList();
            dealer=allies.size()==1 ? allies.get(0).get("id").toInt() : -1;
            form.label(allies.isEmpty() ? "No other deployed allied unit." : "DAMAGE DEALER");
            RadioGroup group=new RadioGroup(host);
            form.body.addView(group);
            for (PyObject ally:allies) {
                int id=ally.get("id").toInt();
                RadioButton choice=choice(group,ally.get("label").toString());
                choice.setChecked(dealer==id);
                choice.setOnClickListener(v -> selectDealer(id));
            }
        }
        question=form.label("");
        range=new RadioGroup(host);
        range.setOrientation(RadioGroup.HORIZONTAL);
        form.body.addView(range);
        choice(range,"No").setOnClickListener(v -> { near=0; update(); });
        choice(range,"Yes  +1 damage").setOnClickListener(v -> { near=1; update(); });

        form.label(multi ? "TARGETS" : "TARGET");
        addTargets(multi, false);
        preview=form.label("");
        if (custom!=null) custom.addTextChangedListener(new android.text.TextWatcher(){
            public void beforeTextChanged(CharSequence s,int st,int c,int a){}
            public void onTextChanged(CharSequence s,int st,int before,int count){update();}
            public void afterTextChanged(android.text.Editable s){}
        });
        selectDealer(dealer);
        form.show(name,"Apply damage",this::submit);
    }

    private void addTargets(boolean multi, boolean repair) {
        for (Map.Entry<PyObject,PyObject> entry:plan.get("targets").asMap().entrySet()) {
            List<PyObject> pair=entry.getValue().asList();
            PyObject unit=pair.get(0), system=pair.get(1);
            CheckBox target=new CheckBox(host);
            target.setTag(entry.getKey().toString());
            target.setTypeface(ConsoleSkin.font(host));
            target.setMinHeight(host.dp(52));
            target.setText(unit.get("label").toString()+(system==null ? "" : " · "+system.get("name")));
            if (repair) target.append(" · HP "+unit.get("hp")+"/"+unit.get("card").get("hp"));
            if (unit.get("id").toInt()!=0) {
                target.setTextColor(ConsoleSkin.TEAM[unit.get("player").toInt()]);
                android.graphics.drawable.Drawable portrait=ConsoleSkin.portrait(host,unit);
                portrait.setBounds(0,0,host.dp(46),host.dp(36));
                target.setCompoundDrawables(portrait,null,null,null);
                target.setCompoundDrawablePadding(host.dp(10));
            }
            target.setOnClickListener(v -> {
                if (!multi) for (CheckBox b:targets) b.setChecked(b==target);
                if (repair) updateRepair(); else update();
            });
            targets.add(target);
            form.body.addView(target);
        }
        if (targets.size()==1) targets.get(0).setChecked(true);
    }

    private String repairKey() {
        for (CheckBox b:targets) if (b.isChecked()) return b.getTag().toString();
        return "";
    }

    private void updateRepair() {
        try {
            preview.setText(plan.callAttr("preview",repairKey()).toString());
            form.enableSubmit(true);
        } catch (PyException e) {
            preview.setText(e.getMessage().replace("ValueError: ",""));
            form.enableSubmit(false);
        }
    }

    private RadioButton choice(RadioGroup group,String label) {
        RadioButton button=new RadioButton(host);
        button.setId(View.generateViewId());
        button.setMinHeight(host.dp(48));
        button.setText(label);
        group.addView(button);
        return button;
    }

    private void selectDealer(int id) {
        dealer=id;
        near=-1;
        range.clearCheck();
        String note=id<0 ? "" : plan.callAttr("judgement",id).toString();
        question.setText(note);
        question.setVisibility(note.isEmpty() ? View.GONE : View.VISIBLE);
        range.setVisibility(id>=0 && plan.callAttr("needs_range",id).toBoolean() ? View.VISIBLE : View.GONE);
        update();
    }

    private String keys() {
        JSONArray keys=new JSONArray();
        for (CheckBox b:targets) if (b.isChecked()) keys.put(b.getTag());
        return keys.toString();
    }

    private List<PyObject> results(String keys,int amount) {
        try {
            return host.read("ability_preview",actor,name,dealer,keys,near,amount).asList();
        } catch (PyException e) {
            throw new IllegalArgumentException(e.getMessage().replace("ValueError: ",""));
        }
    }

    private void update() {
        try {
            int amount=custom==null ? 0 : Integer.parseInt(custom.getText().toString());
            StringBuilder text=new StringBuilder();
            for (PyObject r:results(keys(),amount)) text.append(r.get("summary")).append("\n");
            preview.setText(text.toString().trim());
        } catch (NumberFormatException e) { preview.setText("Enter damage from 1 to 99."); }
        catch (IllegalArgumentException e) { preview.setText(e.getMessage()); }
    }

    private boolean submit() {
        String keys=keys();
        int amount=custom==null ? 0 : form.value(custom,1,99);
        List<PyObject> rows=results(keys,amount);
        for (PyObject row:rows) if (row.get("can_escape").toBoolean()) {
            host.askEscape(row.get("unit_id").toInt(),escape -> {
                if (apply(keys,amount,rows,escape)) form.dismiss();
            });
            return false;
        }
        return apply(keys,amount,rows,false);
    }

    private boolean apply(String keys,int amount,List<PyObject> rows,boolean escape) {
        if (!host.save("ability_damage",actor,name,dealer,keys,near,amount,escape)) return false;
        for (PyObject row:rows) if (row.get("lethal").toBoolean() && !row.get("remote").toBoolean()) {
            int uid=row.get("unit_id").toInt();
            if (uid==0) host.garrisonDefeated(actor);
            else if (escape && row.get("can_escape").toBoolean()) host.escaped(uid);
            else host.unitDefeated(uid);
            break;
        }
        return true;
    }
}
