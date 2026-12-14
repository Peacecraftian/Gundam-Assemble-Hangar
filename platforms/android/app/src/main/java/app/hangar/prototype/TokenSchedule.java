package app.hangar.prototype;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.view.Gravity;
import java.util.Locale;
import android.widget.*;
import com.chaquo.python.PyObject;
import java.util.List;

// Rebuild the stack slots whenever the destination changes. All controls edit the dialog draft.
final class TokenSchedule {
    private final TabletActivity host;
    private final LinearLayout body;
    private final boolean editable, inline;
    private final Runnable changed;
    private final int id,side;
    private int phase,round,position;
    private final LinearLayout slots;
    private LinearLayout phases,rounds;
    private NumberPicker phaseWheel;
    private int phaseCount;
    TokenSchedule(ConsoleForm form,PyObject unit) {
        this(form.host,form.body,unit,true,false,()->{});
    }
    TokenSchedule(TabletActivity host,LinearLayout body,PyObject unit,boolean editable,boolean inline,Runnable changed){
        this.host=host;this.body=body;this.editable=editable;this.inline=inline;this.changed=changed;
        id=unit.get("id").toInt(); side=unit.get("player").toInt();
        phase=unit.get("phase").toInt();round=unit.get("round").toInt();
        int horizon=Math.max(phase,host.match().get("phases").toInt());
        int last=horizon==Integer.MAX_VALUE?horizon:horizon+1;
        boolean paired=inline && last<=12 && host.getResources().getConfiguration().screenWidthDp>=1080;
        LinearLayout pair=paired?new LinearLayout(host):body;
        if(paired){
            pair.setGravity(Gravity.CENTER_VERTICAL);
            body.addView(pair,new LinearLayout.LayoutParams(-1,-2,1));
        }
        LinearLayout phaseBox=group(pair,"Scheduled Phase");
        if(last>12){
            NumberPicker wheel=new NumberPicker(host);phaseWheel=wheel;
            wheel.setMinValue(1);wheel.setMaxValue(last);wheel.setValue(phase);wheel.setWrapSelectorWheel(false);
            wheel.setContentDescription("Scheduled Phase");
            wheel.setEnabled(editable);phaseBox.addView(wheel);
            wheel.setOnValueChangedListener((v,old,next)->{phase=next;resetPosition();changed.run();});
        } else {
            phases=strip(phaseBox,false);
            phaseCount=last;
            buildPhases();
        }
        rounds=strip(group(body,"Scheduled Round"),inline);
        choices(rounds,"Round",10,round,n->{round=n;rounds.invalidate();resetPosition();});
        slots=strip(group(pair,"Stack Position"),false);
        resetPosition();
    }

    private void buildPhases(){
        choices(phases,"Phase",phaseCount,phase,n->{phase=n;resetPosition();});
        if(inline && editable){
            Button add=ConsoleSkin.button(host);
            add.setText("+");add.setContentDescription("Add phase");
            phases.addView(add,cell());
            add.setOnClickListener(v->{
                phase=++phaseCount;
                buildPhases();
                resetPosition();
                changed.run();
                phases.post(()->((HorizontalScrollView)phases.getParent()).fullScroll(android.view.View.FOCUS_RIGHT));
            });
        }
    }

    private LinearLayout group(LinearLayout parent,String title){
        LinearLayout group=new LinearLayout(host);group.setGravity(android.view.Gravity.CENTER_VERTICAL);
        if(parent!=body && parent.getChildCount()>0)group.setPadding(host.dp(9),0,0,0);
        if(!inline)group.setOrientation(LinearLayout.VERTICAL);
        TextView label=ConsoleSkin.title(host,title,14);label.setGravity(android.view.Gravity.START|android.view.Gravity.CENTER_VERTICAL);
        group.addView(label,inline?host.dp(120):-1,-2);
        if(parent==body)parent.addView(group,new LinearLayout.LayoutParams(-1,-2,inline?1:0));
        else parent.addView(group,new LinearLayout.LayoutParams(0,-2,1));
        return group;
    }
    private LinearLayout strip(LinearLayout group,boolean graduated) {
        HorizontalScrollView scroll=new HorizontalScrollView(host);
        scroll.setFillViewport(inline);
        LinearLayout row=graduated?new RoundStrip():new LinearLayout(host);
        scroll.addView(row);
        group.addView(scroll,inline?-1:-2,-2);
        return row;
    }

    /** The ruler scrolls with the ten round keys, even on a narrow display. */
    private final class RoundStrip extends LinearLayout {
        private final Paint paint=new Paint();
        RoundStrip(){
            super(TokenSchedule.this.host);
            setPadding(0,host.dp(20),0,0);
            setWillNotDraw(false);
        }
        @Override protected void onDraw(Canvas canvas){
            super.onDraw(canvas);
            int height=host.dp(18);
            paint.setColor(0xffcfbda2);
            canvas.drawRoundRect(0,0,getWidth(),height,host.dp(2),host.dp(2),paint);
            for(int i=0;i<getChildCount();i++){
                android.view.View key=getChildAt(i);
                if(i+1==round){
                    paint.setColor(ConsoleSkin.AMBER);
                    canvas.drawRect(key.getLeft(),0,key.getRight(),height,paint);
                }
                paint.setColor(0xff52432f);
                for(int tick=0;tick<10;tick++){
                    float x=key.getLeft()+tick*key.getWidth()/10f;
                    canvas.drawLine(x,host.dp(tick==0?3:tick==5?7:12),x,height,paint);
                }
            }
        }
    }

    private LinearLayout.LayoutParams cell(){
        return new LinearLayout.LayoutParams(host.dp(48),host.dp(48),inline?1:0);
    }
    private interface Pick{void select(int i);}
    private void choices(LinearLayout row,String name,int count,int selected,Pick pick) {
        row.removeAllViews();
        int visible=inline && row==slots?Math.max(5,count):count;
        for(int i=1;i<=visible;i++){
            final int value=i;Button b=ConsoleSkin.button(host);b.setText(inline && row==rounds?String.format(Locale.ROOT,"%02d",i):String.valueOf(i));
            b.setContentDescription(name+" "+i);b.setTypeface(inline?ConsoleSkin.font(host):Typeface.MONOSPACE);
            b.setEnabled(editable && i<=count);mark(b,i==selected);row.addView(b,cell());
            b.setOnClickListener(v->{for(int k=0;k<visible;k++)mark((Button)row.getChildAt(k),k+1==value);pick.select(value);changed.run();});
        }
    }
    private void mark(Button b,boolean on) {
        b.setSelected(on);
        if(inline && on){
            CardPanel.key(b,true);
            return;
        }
        ConsoleSkin.finish(b,on?0xff715335:0xff404c4e,on?0xff493521:ConsoleSkin.WELL,on?ConsoleSkin.AMBER:ConsoleSkin.EDGE,ConsoleSkin.INK);
    }
    private void resetPosition() {
        List<PyObject> tokens=host.match().callAttr("tokens",side,phase,round).asList();
        int count=tokens.size()+1;position=count;
        for(int i=0;i<tokens.size();i++) if(tokens.get(i).get("id").toInt()==id){count--;position=i+1;break;}
        choices(slots,"Stack position",count,position,n->position=n);
    }
    void restore(int p,int r,int rank){
        if(p!=phase){
            if(phaseWheel!=null){phaseWheel.setValue(p);phase=phaseWheel.getValue();resetPosition();}
            else {
                if(p>phaseCount){phaseCount=p;buildPhases();}
                phases.getChildAt(p-1).performClick();
            }
        }
        if(r!=round)rounds.getChildAt(r-1).performClick();
        if(rank!=position)slots.getChildAt(rank-1).performClick();
    }
    int[] values(){return new int[]{phase,round,position};}
}
