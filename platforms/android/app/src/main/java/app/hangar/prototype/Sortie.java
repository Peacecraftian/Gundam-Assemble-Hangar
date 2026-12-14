package app.hangar.prototype;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Typeface;
import android.graphics.drawable.BitmapDrawable;
import java.io.InputStream;
import java.io.IOException;
import java.util.HashMap;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import com.chaquo.python.PyException;
import com.chaquo.python.PyObject;
import org.json.JSONArray;
import java.util.ArrayList;
import java.util.List;

final class Sortie extends LinearLayout {
    private final Activity activity;
    private final HashMap<String,Bitmap> thumbnails = new HashMap<>();
    private final PyObject session;
    private final Typeface font;
    private final Runnable onStart;
    private final List<PyObject> cards;
    private final List<List<String>> squads = new ArrayList<>();
    private final EditText[] names = new EditText[2];
    private final LinearLayout[] lists = new LinearLayout[2];
    private final ArrayList<String> scenarioIds = new ArrayList<>();
    private final Spinner scenario;
    private final Button phaseValue;
    private int phaseCount = 2;
    private final TextView readiness;
    private final TextView[] counts = new TextView[2];
    private final Button[] addButtons = new Button[2];
    private final SortiePanel.Counter[] stats = new SortiePanel.Counter[3];
    private TextView cardName, cardTitle, cardCode, selectedRow;
    private ImageView fullCard;
    private PyObject inspected;
    private final Button start;
    private final boolean saved;

    Sortie(Activity activity, PyObject session, Typeface font, Runnable onStart, Runnable resume) {
        super(activity);
        this.activity = activity;
        this.session = session;
        this.font = font;
        this.onStart = onStart;
        saved = session.get("match") != null;
        cards = new ArrayList<>(session.get("catalog").asMap().values());
        cards.sort((a,b) -> a.get("name").toString().compareToIgnoreCase(b.get("name").toString()));
        ConsoleSkin.background(this);
        setOrientation(VERTICAL);
        setFocusableInTouchMode(true);
        setOnApplyWindowInsetsListener((v, insets) -> {
            v.setPadding(dp(16)+insets.getSystemWindowInsetLeft(),dp(8)+insets.getSystemWindowInsetTop(),
                    dp(16)+insets.getSystemWindowInsetRight(),dp(8)+insets.getSystemWindowInsetBottom());
            return insets;
        });
        addView(((TabletActivity)activity).header(0));
        boolean wide = getResources().getConfiguration().screenWidthDp >= 900;
        boolean tall = getResources().getConfiguration().screenHeightDp >= 700;
        if (wide && tall) {
            LinearLayout intro = new LinearLayout(activity);
            intro.setGravity(Gravity.CENTER_VERTICAL);
            TextView heading=text("Mission Sortie",25);
            heading.setTextColor(ConsoleSkin.INK);
            intro.addView(heading);
            TextView hint = text("Tap to inspect. Hold and drag cards into a squad or drag to reorder.",13);
            hint.setTextColor(0xffb4bcb5);
            hint.setPadding(dp(22),0,0,0);
            intro.addView(hint);
            addView(intro,-1,dp(48));
        }
        LinearLayout columns = new LinearLayout(activity);
        LinearLayout assembly = this;
        if (wide) {
            catalogPanel(columns);
            inspectionPanel(columns);
            assembly = column(columns,38,false);
            assembly.addView(SortiePanel.rail(activity,"03","Squad Assembly",false));
        }
        LinearLayout options = new LinearLayout(activity);
        options.setGravity(Gravity.CENTER_VERTICAL);
        assembly.addView(options,-1,dp(54));
        scenario = BridgeDialog.spinner(activity);
        scenario.setContentDescription("Choose scenario");
        scenario.setBackground(ConsoleSkin.plate(activity,0xff151a1b,ConsoleSkin.WELL,ConsoleSkin.EDGE));
        setScenarios("");
        options.addView(scenario, new LayoutParams(0,dp(46),1));
        TextView phaseLabel = text("PHASES",11);
        phaseLabel.setPadding(dp(7),0,dp(4),0);
        options.addView(phaseLabel);
        Button down=button("−",()->setPhases(phaseCount-1));
        down.setContentDescription("Decrease phases");
        options.addView(down,dp(48),dp(48));
        phaseValue = button("02",this::choosePhases);
        phaseValue.setContentDescription("Phases 2");
        options.addView(phaseValue,dp(48),dp(48));
        Button up=button("+",()->setPhases(phaseCount+1));
        up.setContentDescription("Increase phases");
        options.addView(up,dp(48),dp(48));
        addView(columns,new LayoutParams(-1,0,1));
        for (int side=0;side<2;side++) buildSquad(wide ? assembly : columns,side,wide);
        if (wide) {
            LinearLayout actions = new LinearLayout(activity);
            for(int side=0;side<2;side++) {
                final int player = side;
                Button add = button("",()->addSelection(player));
                add.setTextSize(14);
                CardPanel.key(add,false);
                actions.addView(add,new LayoutParams(0,dp(50),1));
                addButtons[side] = add;
            }
            assembly.addView(actions);
        }
        LinearLayout footer = new LinearLayout(activity);
        footer.setGravity(Gravity.CENTER_VERTICAL);
        footer.setBackground(ConsoleSkin.plate(activity,0xff343e40,0xff242b2d,ConsoleSkin.EDGE));
        readiness = text("",13);
        readiness.setPadding(dp(10),0,dp(4),0);
        footer.addView(readiness,new LayoutParams(0,-2,1));
        Button fullscreen=button(TabletDisplay.label(activity),()->{});
        fullscreen.setOnClickListener(v->{TabletDisplay.toggle(activity); fullscreen.setText(TabletDisplay.label(activity));});
        footer.addView(fullscreen);
        addView(footer);
        if (saved) footer.addView(button("Resume match",resume));
        start = button("Start match",this::confirmStart);
        CardPanel.key(start,true);
        start.setCompoundDrawables(ConsoleSkin.hazard(activity),null,null,null);
        start.setCompoundDrawablePadding(dp(8));
        footer.addView(start,dp(158),dp(52));
        updateStart();
    }

    private void setPhases(int count) {
        phaseCount = Math.max(1,Math.min(99,count));
        phaseValue.setText(String.format(java.util.Locale.ROOT,"%02d",phaseCount));
        phaseValue.setContentDescription("Phases "+phaseCount);
    }

    private void choosePhases() {
        NumberPicker picker = new NumberPicker(activity);
        picker.setMinValue(1);
        picker.setMaxValue(99);
        picker.setValue(phaseCount);
        picker.setDescendantFocusability(FOCUS_BLOCK_DESCENDANTS);
        ConsoleSkin.dialog(activity).setTitle("Phases").setView(picker)
                .setPositiveButton("Apply",(d,w)->setPhases(picker.getValue()))
                .setNegativeButton("Cancel",null).show();
    }

    void refreshScenarios() {
        setScenarios(scenarioIds.get(scenario.getSelectedItemPosition()));
    }

    private void setScenarios(String selected) {
        scenarioIds.clear(); scenarioIds.add("");
        ArrayList<String> labels=new ArrayList<>(); labels.add("No scenario");
        session.get("scenarios").asMap().forEach((id,name) -> {
            scenarioIds.add(id.toString()); labels.add(name.toString());
        });
        scenario.setAdapter(new ArrayAdapter<String>(activity,android.R.layout.simple_spinner_dropdown_item,labels) {
            @Override public View getView(int pos,View convert,android.view.ViewGroup parent) {
                TextView label = ConsoleSkin.title(activity,getItem(pos)+"  ▾",14);
                label.setGravity(Gravity.CENTER_VERTICAL);
                label.setPadding(dp(8),0,dp(3),0);
                return label;
            }
        });
        scenario.setSelection(Math.max(0,scenarioIds.indexOf(selected)));
    }

    private LinearLayout column(LinearLayout parent,int weight,boolean warm) {
        LinearLayout panel = new LinearLayout(activity);
        panel.setOrientation(VERTICAL);
        if (warm) panel.setBackground(CardPanel.smoothSurround(activity));
        else ConsoleSkin.panel(panel,ConsoleSkin.PANEL);
        panel.setPadding(dp(7),dp(7),dp(7),dp(6));
        LayoutParams p = new LayoutParams(0,-1,weight);
        p.setMargins(dp(3),dp(5),dp(3),dp(6));
        parent.addView(panel,p);
        return panel;
    }

    private void buildSquad(LinearLayout columns, int side, boolean stacked) {
        squads.add(new ArrayList<>());
        LinearLayout panel = new LinearLayout(activity);
        panel.setOrientation(VERTICAL);
        panel.setBackground(ConsoleSkin.plate(activity,ConsoleSkin.WELL,0xff14191a,0xff0c1111));
        panel.setPadding(dp(2),dp(2),dp(2),dp(2));
        LayoutParams column = stacked ? new LayoutParams(-1,0,1) : new LayoutParams(0,-1,1);
        column.setMargins(dp(2),0,dp(2),dp(4));
        columns.addView(panel,column);
        LinearLayout identity = new LinearLayout(activity);
        identity.setBackground(CardPanel.playerPlate(activity,side));
        identity.setGravity(Gravity.CENTER_VERTICAL);
        // Keep the full 48dp name and picker targets inside the enamel lip.
        identity.setPadding(dp(11),dp(5),dp(9),dp(5));
        panel.addView(identity,-1,dp(48)+2*dp(5));
        String team = side==0 ? "Blue" : "Red";
        TextView player = text("P"+(side+1),12);
        player.setTextColor(CardPanel.PLAYER_TAG);
        identity.addView(player);
        EditText name = new EditText(activity);
        name.setSingleLine(true);
        name.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_WORDS);
        name.setText(team);
        name.setSelectAllOnFocus(true);
        name.setContentDescription(team+" player name");
        name.setTypeface(font);
        name.setTextSize(16);
        name.setTextColor(CardPanel.PLAYER_INK[side]);
        name.setPadding(dp(8),0,dp(4),0);
        name.setBackgroundTintList(new android.content.res.ColorStateList(
                new int[][]{{android.R.attr.state_focused},{}},
                new int[]{0xffd1edff,android.graphics.Color.TRANSPARENT}));
        names[side]=name;
        identity.addView(name,new LayoutParams(0,dp(48),1));
        counts[side] = text("0 units",12);
        counts[side].setTextColor(ConsoleSkin.TEAM[side]);
        identity.addView(counts[side]);
        Button choose = button(stacked ? "+" : "Add unit to "+team,() -> chooseCard(side,squads.get(side).size()));
        choose.setContentDescription("Add unit to "+team);
        if(stacked) {
            choose.setTextSize(22);
            identity.addView(choose,dp(48),dp(48));
        } else {
            CardPanel.key(choose,false);
            panel.addView(choose);
        }
        ScrollView scroll = new ScrollView(activity);
        panel.addView(scroll,new LayoutParams(-1,0,1));
        lists[side] = new LinearLayout(activity);
        lists[side].setOrientation(VERTICAL);
        scroll.setFillViewport(true);scroll.addView(lists[side]);
        enableDrop(scroll,side);
    }

    private void catalogPanel(LinearLayout columns){
        LinearLayout catalog=column(columns,27,false);
        LinearLayout rail=SortiePanel.rail(activity,"01","Unit Catalog",false);
        TextView total=text(cards.size()+" cards",12);
        rail.addView(total);
        catalog.addView(rail);
        EditText search=new EditText(activity);
        search.setSingleLine(true);
        search.setHint("Search name or card ID");
        search.setTextSize(15);
        search.setTextColor(ConsoleSkin.INK);
        search.setHintTextColor(0xffb4bcb5);
        search.setPadding(dp(8),0,dp(6),0);
        search.setBackground(ConsoleSkin.plate(activity,0xff141a1b,ConsoleSkin.WELL,ConsoleSkin.EDGE));
        LayoutParams searchBox=new LayoutParams(-1,dp(48));
        searchBox.setMargins(0,dp(6),0,dp(6));
        LinearLayout searchRow=new LinearLayout(activity);
        searchRow.addView(search,new LayoutParams(0,-1,1));
        Button clear=button("×",()->search.setText(""));
        clear.setContentDescription("Clear search");
        clear.setTextSize(22);
        searchRow.addView(clear,dp(48),-1);
        catalog.addView(searchRow,searchBox);
        ScrollView scroll=new ScrollView(activity);
        catalog.addView(scroll,new LayoutParams(-1,0,1));
        LinearLayout rows=new LinearLayout(activity);
        rows.setOrientation(VERTICAL);
        scroll.addView(rows);
        for(PyObject card:cards){
            String number=card.get("number").toString();
            TextView tile=text(card.get("name")+"\n"+number,15);
            tile.setGravity(Gravity.CENTER_VERTICAL);tile.setMinHeight(dp(54));tile.setPadding(dp(5),0,dp(5),0);
            portrait(tile,card);rows.addView(tile);
            tile.setTag(normalize(card.get("name")+" "+card.get("title")+" "+number));
            tile.setContentDescription("Catalog "+card.get("name")+" "+number);
            catalogStyle(tile,false);
            tile.setOnFocusChangeListener((v,focused)->catalogStyle(tile,selectedRow==tile));
            tile.setFocusable(true);
            tile.setOnClickListener(v->{
                if (tile == selectedRow) viewCard(card);
                else inspect(tile,card);
            });
            tile.setOnLongClickListener(v->v.startDragAndDrop(null,new android.view.View.DragShadowBuilder(v),number,0));
        }
        search.addTextChangedListener(new android.text.TextWatcher(){
            public void beforeTextChanged(CharSequence s,int a,int c,int n){}
            public void onTextChanged(CharSequence s,int a,int b,int c){
                String q=normalize(s.toString());
                int hits=0;
                for(int i=0;i<rows.getChildCount();i++){
                    android.view.View item=rows.getChildAt(i);
                    item.setVisibility(item.getTag().toString().contains(q)?VISIBLE:GONE);
                    if(item.getVisibility()==VISIBLE) hits++;
                }
                total.setText(hits+" / "+cards.size());
                if(selectedRow!=null && selectedRow.getVisibility()!=VISIBLE) inspect(null,null);
                scroll.scrollTo(0,0);
            }
            public void afterTextChanged(android.text.Editable s){}
        });
    }

    private void inspectionPanel(LinearLayout columns) {
        LinearLayout panel=column(columns,35,true);
        panel.addView(SortiePanel.rail(activity,"02","Card Inspection",true));
        LinearLayout info=new LinearLayout(activity);
        info.setGravity(Gravity.CENTER_VERTICAL);
        cardName=ConsoleSkin.title(activity,"No card selected",18);
        cardName.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        info.addView(cardName,new LayoutParams(0,-2,1));
        cardCode=SortiePanel.tag(activity,"–");
        info.addView(cardCode);
        panel.addView(info,-1,dp(36));
        cardTitle=text("Tap a unit in the catalog to inspect it.",13);
        cardTitle.setTextColor(0xffd0c3b1);
        cardTitle.setMaxLines(2);
        panel.addView(cardTitle);
        fullCard=new SortiePanel.Inspection(activity);
        fullCard.setOnClickListener(v->{if(inspected!=null)viewCard(inspected);});
        fullCard.setEnabled(false);
        fullCard.setFocusable(true);
        LayoutParams area=new LayoutParams(-1,0,1);
        area.setMargins(0,dp(6),0,dp(6));
        panel.addView(fullCard,area);
        LinearLayout bank=new LinearLayout(activity);
        bank.setBackground(CardPanel.well(activity));
        bank.setPadding(dp(3),dp(4),dp(3),dp(4));
        stats[0]=new SortiePanel.Counter(activity,"PRINTED HP","♥",0xffff6494);
        stats[1]=new SortiePanel.Counter(activity,"VP VALUE","⚑",ConsoleSkin.AMBER);
        stats[2]=new SortiePanel.Counter(activity,"START ROUND","◷",ConsoleSkin.TEAM[0]);
        for(SortiePanel.Counter counter:stats)bank.addView(counter,new LayoutParams(0,-1,1));
        panel.addView(bank,-1,dp(72));
    }

    private void catalogStyle(TextView tile,boolean selected) {
        tile.setSelected(selected);
        int rim=tile.isFocused()?0xffd1edff:selected?ConsoleSkin.AMBER:0xff151a1c;
        tile.setBackground(ConsoleSkin.plate(activity,selected?0xff543c26:0xff242c2e,
                selected?0xff392f25:ConsoleSkin.WELL,rim));
        tile.setTextColor(selected?ConsoleSkin.AMBER:ConsoleSkin.INK);
    }

    private void inspect(TextView row,PyObject card) {
        if(selectedRow!=null){
            catalogStyle(selectedRow,false);
        }
        selectedRow=row;
        inspected=card;
        if(row!=null){
            catalogStyle(row,true);
        }
        cardName.setText(card==null?"No card selected":card.get("name").toString());
        cardTitle.setText(card==null?"Tap a unit in the catalog to inspect it.":card.get("title").toString()
                +(card.get("mass_produced").toBoolean()?" · Mass Produced":""));
        cardCode.setText(card==null?"–":card.get("number").toString());
        fullCard.setEnabled(card!=null);
        fullCard.setContentDescription(card==null?null:"View "+card.get("name")+" "+card.get("number"));
        fullCard.setImageDrawable(card==null?null:ConsoleSkin.art(activity,sortieImage(card)));
        String[] fields={"hp","vp","timeline"};
        for(int i=0;i<stats.length;i++){
            PyObject value=card==null?null:card.get(fields[i]);
            stats[i].setValue(value==null?-1:value.toInt());
        }
        updateStart();
    }

    private boolean canAdd(int side) {
        return inspected!=null && (inspected.get("mass_produced").toBoolean()
                || !squads.get(side).contains(inspected.get("number").toString()));
    }

    private void addSelection(int side) {
        if(!canAdd(side))return;
        squads.get(side).add(inspected.get("number").toString());
        drawSquad(side);
        ScrollView scroll=(ScrollView)lists[side].getParent();
        scroll.post(()->scroll.fullScroll(FOCUS_DOWN));
    }

    private void enableDrop(ScrollView scroll,int side){
        LinearLayout list=lists[side];
        android.graphics.drawable.ColorDrawable line=new android.graphics.drawable.ColorDrawable(ConsoleSkin.AMBER);
        scroll.setOnDragListener((v,event)->{
            Object drag=event.getLocalState();
            if(!(drag instanceof String) && (!(drag instanceof int[]) || ((int[])drag)[0]!=side)) return false;
            List<String> squad=squads.get(side);
            switch(event.getAction()){
                case android.view.DragEvent.ACTION_DRAG_STARTED:return true;
                case android.view.DragEvent.ACTION_DRAG_LOCATION:
                case android.view.DragEvent.ACTION_DROP:
                    float y=event.getY();int slot=0;
                    while(slot<list.getChildCount()){
                        android.view.View row=list.getChildAt(slot);
                        if(y+scroll.getScrollY()<row.getTop()+row.getHeight()*.5f)break;
                        slot++;
                    }
                    if(event.getAction()==android.view.DragEvent.ACTION_DROP){
                        list.getOverlay().remove(line);
                        if(drag instanceof String){
                            String number=(String)drag;PyObject card=session.get("catalog").asMap().get(PyObject.fromJava(number));
                            if(squad.contains(number) && !card.get("mass_produced").toBoolean())
                                Toast.makeText(activity,"Only Mass Produced units may be duplicated.",Toast.LENGTH_SHORT).show();
                            else {squad.add(slot,number);drawSquad(side);}
                        } else {int from=((int[])drag)[1];moveSlot(side,from,slot>from?slot-1:slot);}
                    }else{
                        int top=slot==0?0:list.getChildAt(slot-1).getBottom()-dp(2);
                        line.setBounds(0,top,list.getWidth(),top+dp(3));list.getOverlay().add(line);
                        if(y<dp(24))scroll.scrollBy(0,-dp(5));else if(y>scroll.getHeight()-dp(24))scroll.scrollBy(0,dp(5));
                    }
                    return true;
                case android.view.DragEvent.ACTION_DRAG_EXITED:
                case android.view.DragEvent.ACTION_DRAG_ENDED:list.getOverlay().remove(line);return true;
                default:return true;
            }
        });
    }

    private void chooseCard(int side,int insertAt) {
        List<String> squad = squads.get(side);
        ArrayList<PyObject> available = new ArrayList<>();
        ArrayList<String> labels = new ArrayList<>();
        for (PyObject card : cards) {
            String number = card.get("number").toString();
            if (!card.get("mass_produced").toBoolean() && squad.contains(number)) continue;
            available.add(card);
            labels.add(card.get("name")+" · "+card.get("title")+" · "+number);
        }
        LinearLayout panel=new LinearLayout(activity);
        panel.setOrientation(VERTICAL);
        panel.setFocusableInTouchMode(true);
        EditText search=new EditText(activity);
        search.setSingleLine(); search.setHint("Search Units by name, title or card number");
        panel.addView(search);
        ListView list=new ListView(activity);
        panel.addView(list,new LayoutParams(-1,dp(280)));
        ArrayList<Integer> hits=new ArrayList<>();
        ArrayAdapter<String> adapter=new ArrayAdapter<String>(activity,android.R.layout.simple_list_item_1) {
            @Override public android.view.View getView(int pos,android.view.View recycled,android.view.ViewGroup parent) {
                LinearLayout row=recycled instanceof LinearLayout ? (LinearLayout)recycled : null;
                if (row==null) {
                    row=new LinearLayout(activity);
                    row.setGravity(Gravity.CENTER_VERTICAL);
                    TextView item=text("",16); row.addView(item,new LayoutParams(0,-2,1));
                    Button inspect=button("View card",()->{});
                    inspect.setFocusable(false);
                    row.addView(inspect);
                    row.setPadding(dp(8),0,dp(4),0);
                }
                PyObject card=available.get(hits.get(pos));
                TextView item=(TextView)row.getChildAt(0);
                item.setText(getItem(pos)); portrait(item,card);
                Button inspect=(Button)row.getChildAt(1);
                inspect.setContentDescription("View "+card.get("name")+" "+card.get("number"));
                inspect.setOnClickListener(v->viewCard(card));
                return row;
            }
        };
        list.setAdapter(adapter);
        Runnable filter=()->{
            String q=normalize(search.getText().toString());
            hits.clear(); adapter.clear();
            for(int i=0;i<labels.size();i++) if(normalize(labels.get(i)).contains(q)) {
                hits.add(i); adapter.add(labels.get(i));
            }
            adapter.notifyDataSetChanged();
        };
        search.addTextChangedListener(new android.text.TextWatcher(){
            public void beforeTextChanged(CharSequence s,int a,int c,int n){}
            public void onTextChanged(CharSequence s,int a,int b,int c){filter.run();}
            public void afterTextChanged(android.text.Editable s){}
        });
        filter.run();
        AlertDialog dialog=ConsoleSkin.dialog(activity).setTitle("Unit Catalog").setView(panel).setNegativeButton("Cancel",null).create();
        list.setOnItemClickListener((parent,v,pos,id)->{
            squad.add(insertAt,available.get(hits.get(pos)).get("number").toString());
            drawSquad(side); dialog.dismiss();
        });
        dialog.show();
    }

    private String normalize(String label) {
        return java.text.Normalizer.normalize(label,java.text.Normalizer.Form.NFKD)
                .replaceAll("\\p{M}+","").replace("’","'").trim().toLowerCase(java.util.Locale.ROOT);
    }

    private String sortieImage(PyObject card) {
        return ConsoleSkin.sortieImage(activity, card.get("number").toString(), card.get("image").toString());
    }

    private void viewCard(PyObject card) {
        new ConsoleMenus((TabletActivity)activity).displayCard(card, false, sortieImage(card));
    }

    private void portrait(TextView label, PyObject card) {
        String path = sortieImage(card);
        Bitmap thumbnail = thumbnails.get(path);
        if (thumbnail == null) {
            try (InputStream image = activity.getAssets().open(path)) {
                BitmapFactory.Options options = new BitmapFactory.Options();
                options.inSampleSize = 4;
                thumbnail = BitmapFactory.decodeStream(image, null, options);
            } catch (IOException e) {
                throw new IllegalStateException(path, e);
            }
            if (thumbnail == null) throw new IllegalStateException("Unreadable card: " + path);
            // Keep rules text out of small portraits when the full-art front is available.
            if (path.startsWith("sortie/")) {
                int h = Math.round(thumbnail.getHeight()*.65f);
                int w = Math.min(thumbnail.getWidth(), Math.round(h*1.55f));
                thumbnail = Bitmap.createBitmap(thumbnail,(thumbnail.getWidth()-w)/2,0,w,h);
            }
            thumbnails.put(path, thumbnail);
        }
        BitmapDrawable icon = new BitmapDrawable(getResources(), thumbnail);
        int height = dp(44);
        icon.setBounds(0, 0, Math.round(height * thumbnail.getWidth() / (float)thumbnail.getHeight()), height);
        label.setCompoundDrawables(icon,null,null,null);
        label.setCompoundDrawablePadding(dp(8));
    }
    private void moveSlot(int side,int from,int to) {
        List<String> squad=squads.get(side);
        if(to>=0 && to<squad.size() && from!=to) { squad.add(to,squad.remove(from)); drawSquad(side); }
    }

    private void drawSquad(int side) {
        LinearLayout list = lists[side];
        list.removeAllViews();
        List<String> squad=squads.get(side);
        for (int index=0; index<squad.size(); index++) {
            final int slot=index;
            String number=squad.get(index);
            PyObject card=session.get("catalog").asMap().get(PyObject.fromJava(number));
            LinearLayout row = new LinearLayout(activity);
            row.setGravity(Gravity.CENTER_VERTICAL);
            list.addView(row);
            TextView badge=ConsoleSkin.title(activity,String.format(java.util.Locale.ROOT,"%02d",slot+1),13);
            badge.setTypeface(ConsoleSkin.digits(activity));
            badge.setTextColor(ConsoleSkin.TEAM[side]);
            badge.setBackground(ConsoleSkin.plate(activity,ConsoleSkin.HOUSING[side],ConsoleSkin.WELL,ConsoleSkin.EDGE));
            row.addView(badge,dp(26),dp(28));
            TextView label=text(card.get("name")+"\n"+number,14);
            label.setTextColor(ConsoleSkin.INK);
            label.setPadding(dp(6),0,0,0);
            label.setContentDescription("Slot "+(slot+1)+" "+card.get("name")+" "+number);
            portrait(label,card);
            row.addView(label,new LayoutParams(0,-2,1));
            label.setMinHeight(dp(52)); label.setGravity(Gravity.CENTER_VERTICAL);
            label.setOnClickListener(v->ConsoleSkin.dialog(activity).setTitle(card.get("name").toString())
                    .setItems(new String[]{"Insert unit before","Move earlier","Move later","View card"},(d,i)->{
                        if(i==0) chooseCard(side,slot);
                        else if(i==3) viewCard(card);
                        else moveSlot(side,slot,slot+(i==1?-1:1));
                    }).setNegativeButton("Cancel",null).show());
            label.setOnLongClickListener(v->v.startDragAndDrop(null,new android.view.View.DragShadowBuilder(row),new int[]{side,slot},0));
            Button remove=button("−",() -> { squad.remove(slot); drawSquad(side); });
            remove.setMinWidth(dp(48));
            remove.setMinimumWidth(dp(48));
            remove.setContentDescription("Remove "+(side==0?"Blue":"Red")+" slot "+(slot+1));
            row.addView(remove);
        }
        updateStart();
    }

    private void updateStart() {
        boolean ready=!squads.get(0).isEmpty() && !squads.get(1).isEmpty();
        start.setEnabled(ready);
        readiness.setText(ready?"●  Ready to start":"Add a unit to each squad");
        readiness.setTextColor(ready?0xffb2d98a:ConsoleSkin.AMBER);
        for(int i=0;i<2;i++){
            int n=squads.get(i).size();
            counts[i].setText(n+(n==1?" unit":" units"));
            if(addButtons[i]==null)continue;
            boolean can=canAdd(i);
            String player="Player "+(i+1);
            addButtons[i].setEnabled(can);
            addButtons[i].setText(inspected!=null && !can?"In "+player+" Squad":"+  Add to "+player);
        }
    }
    private void confirmStart() {
        for (EditText name : names) if (name.getText().toString().trim().isEmpty()) {
            name.setError("Enter a player name"); name.requestFocus(); return;
        }
        if (saved) ConsoleSkin.dialog(activity).setTitle("Replace saved match?")
                .setMessage("Starting this match replaces the saved match and its undo history.")
                .setNegativeButton("Cancel",null).setPositiveButton("Start match",(d,w)->startMatch()).show();
        else startMatch();
    }
    private void startMatch() {
        try {
            session.callAttr("start",names[0].getText().toString(),names[1].getText().toString(),
                    phaseCount,scenarioIds.get(scenario.getSelectedItemPosition()),new JSONArray(squads).toString());
        } catch (PyException e) {
            ConsoleSkin.dialog(activity).setTitle("Check the entry").setMessage(e.getMessage()).setPositiveButton("OK",null).show();
            return;
        }
        onStart.run();
    }
    private TextView text(String value,int size) {
        TextView label = new TextView(activity);
        label.setTypeface(font); label.setTextSize(size); label.setText(value);
        return label;
    }
    private Button button(String label,Runnable click) {
        Button b = ConsoleSkin.button(activity);
        b.setText(label); b.setMinHeight(dp(48)); b.setOnClickListener(v -> click.run());
        return b;
    }
    private int dp(int n) { return Math.round(n*getResources().getDisplayMetrics().density); }
}
