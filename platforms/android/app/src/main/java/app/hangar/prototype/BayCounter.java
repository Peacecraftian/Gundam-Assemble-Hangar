package app.hangar.prototype;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.widget.*;

// Keep the editable number authoritative, including when the visual meter is full.
final class BayCounter extends LinearLayout {
    private final EditText field;
    private final int maximum;
    private final Button minus, plus;
    private final boolean editable;
    private Meter meter;

    BayCounter(TabletActivity host,String name,String icon,int initial,int maximum,int segments,int color,
               boolean editable,Runnable changed) {
        super(host);
        this.maximum=maximum;this.editable=editable;
        setOrientation(VERTICAL);
        setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout row=new LinearLayout(host);
        row.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout body=new LinearLayout(host);
        body.setOrientation(VERTICAL);
        LinearLayout heading=new LinearLayout(host);
        heading.setGravity(Gravity.CENTER_VERTICAL);
        TextView caption=ConsoleSkin.title(host,name.toUpperCase(java.util.Locale.ROOT),segments>0?13:12);
        heading.addView(caption,new LayoutParams(0,-2,1));
        if(segments>0){
            Drawable symbol=ConsoleSkin.art(host,"unit-tokens/"+icon+".png");
            symbol.setBounds(0,0,host.dp(21),host.dp(21));
            caption.setCompoundDrawables(symbol,null,null,null);
            caption.setCompoundDrawablePadding(host.dp(4));
            caption.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
        }else{
            caption.setTextColor(0xffc9cfc9);
            caption.setTypeface(Typeface.MONOSPACE);
            addView(heading);
        }
        addView(row);
        minus=step(host,row,name,-1);
        field=new DrumField(host);
        field.setSingleLine(true);field.setSelectAllOnFocus(true);
        field.setInputType(InputType.TYPE_CLASS_NUMBER);
        field.setGravity(Gravity.CENTER);field.setTextSize(17);
        field.setText(String.valueOf(initial));field.setContentDescription(name);field.setEnabled(editable);
        if(segments>0){
            LayoutParams middle=new LayoutParams(0,-2,1);
            middle.setMargins(host.dp(5),0,host.dp(5),0);
            row.addView(body,middle);
            body.addView(heading);
            heading.addView(field,host.dp(54),host.dp(40));
            if(maximum!=Integer.MAX_VALUE){
                TextView limit=ConsoleSkin.title(host," / "+maximum,12);
                limit.setTextColor(0xffc5cdc7);
                heading.addView(limit);
            }
            meter=new Meter(host,segments,color);
            body.addView(meter,-1,host.dp(17));
        } else {
            LinearLayout dial=new LinearLayout(host);
            int width=host.getResources().getConfiguration().screenWidthDp;
            // At smaller widths the panels stack, giving the upgrade dials a full row.
            boolean compact=width>=1080 && width<1230;
            dial.setOrientation(compact?VERTICAL:HORIZONTAL);
            dial.setGravity(Gravity.CENTER);
            dial.setBackground(ConsoleSkin.plate(host,0xff101313,ConsoleSkin.WELL,0xff0f1111));
            row.addView(dial,new LayoutParams(0,host.dp(ServiceBay.UPGRADE_TILE_HEIGHT_DP),1));
            ImageButton token=new ImageButton(host);
            token.setPadding(0,0,0,0);
            token.setScaleType(ImageView.ScaleType.FIT_CENTER);token.setBackgroundColor(0);
            token.setImageDrawable(ServiceBay.upgradeIcon(host,icon));token.setContentDescription("Add "+name+" upgrade");
            token.setOnClickListener(v->adjust(1));token.setEnabled(editable);
            dial.addView(token,compact?-1:host.dp(34),host.dp(34));
            dial.addView(field,compact?new LayoutParams(-1,0,1):new LayoutParams(0,host.dp(40),1));
        }
        plus=step(host,row,name,1);
        field.addTextChangedListener(new TextWatcher(){
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){refresh(segments);changed.run();}
            public void afterTextChanged(Editable e){}
        });
        refresh(segments);
    }
    private Button step(TabletActivity host,LinearLayout row,String name,int delta){
        Button b=ConsoleSkin.button(host);b.setText(delta<0?"−":"+");b.setTextSize(21);
        b.setContentDescription((delta<0?"Decrease ":"Increase ")+name);
        b.setOnClickListener(v->adjust(delta));
        CardPanel.key(b,false);
        row.addView(b,host.dp(48),host.dp(55));
        return b;
    }
    boolean positive(){int n=parsed();return n>0 && n<=maximum;}
    private int parsed(){
        try{return Integer.parseInt(raw());}catch(NumberFormatException e){return -1;}
    }
    void restore(String text){field.setText(text);}
    String raw(){return field.getText().toString();}
    int value(){
        int n=parsed();
        if(n>=0 && n<=maximum)return n;
        field.requestFocus();
        throw new IllegalArgumentException("Check "+field.getContentDescription()+" (0–"+maximum+").");
    }
    private void adjust(int delta){
        int n=parsed();if(n>=0 && n<=maximum)field.setText(String.valueOf(Math.max(0,Math.min((long)maximum,(long)n+delta))));
    }
    private void refresh(int segments){
        int n=parsed();
        minus.setEnabled(editable && n>0 && n<=maximum);plus.setEnabled(editable && n>=0 && n<maximum);
        if(meter!=null){
            meter.filled=maximum==Integer.MAX_VALUE ? Math.max(0,Math.min(n,segments)):
                    Math.round(Math.max(0,Math.min(n,maximum))/(float)maximum*segments);
            meter.invalidate();
        }
    }
    /** Paint drums only while idle. Selection, input, accessibility and validation use the real field. */
    private static final class DrumField extends EditText {
        private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
        private final int gap;
        DrumField(TabletActivity host){
            super(host);
            gap=host.dp(2);
            setBackground(ConsoleSkin.plate(host,0xff080909,0xff171919,0xff0e0e0c));
            setPadding(gap,0,gap,0);
            setIncludeFontPadding(false);
            setTextColor(ConsoleSkin.INK);
            setTypeface(ConsoleSkin.font(host));
            paint.setTypeface(ConsoleSkin.font(host));
            paint.setTextAlign(Paint.Align.CENTER);
            setOnFocusChangeListener((v,focused)->{
                if(!focused)scrollTo(0,0);
                invalidate();
            });
        }
        @Override protected void onDraw(Canvas c){
            String text=getText().toString();
            if(isFocused() || text.isEmpty() || text.length()>2){
                super.onDraw(c);
                return;
            }
            // A centered single-line EditText can have a large negative scroll offset.
            // Draw in view coordinates even after Android positions its text layout.
            c.save();
            c.translate(getScrollX(),getScrollY());
            if(text.length()==1)text="0"+text;
            float mid=getHeight()*.5f;
            float half=Math.min(getWidth()*.5f,mid*1.45f);
            c.translate(getWidth()*.5f-half,0);
            paint.setTextSize(Math.min(mid*1.35f,half*.96f));
            for(int i=0;i<2;i++){
                float x=i*half;
                paint.setColor(0xff333536);
                c.drawRoundRect(x+gap,gap,x+half-gap,getHeight()-gap,gap,gap,paint);
                paint.setColor(0xff232425);
                c.drawRect(x+gap,mid,x+half-gap,getHeight()-gap,paint);
                paint.setColor(0xfffff1d6);
                c.drawText(text,i,i+1,x+half/2,mid-(paint.ascent()+paint.descent())/2,paint);
                paint.setColor(0x99040301);
                c.drawRect(x,mid,x+half,mid+Math.max(1,gap/3),paint);
            }
            c.restore();
        }
    }

    private static final class Meter extends View{
        final Paint paint=new Paint();final int segments,color;int filled;
        Meter(TabletActivity host,int segments,int color){super(host);this.segments=segments;this.color=color;}
        @Override protected void onDraw(Canvas c){
            float edge=ConsoleSkin.dp(getContext(),3);
            paint.setColor(0xff0c1010);
            c.drawRoundRect(0,0,getWidth(),getHeight(),edge,edge,paint);
            float pitch=(getWidth()-edge*2)/(float)segments;
            float gap=Math.min(pitch*.2f,getResources().getDisplayMetrics().density*2);
            for(int i=0;i<segments;i++){
                paint.setColor(i<filled?color:0xff455153);
                float x=edge+i*pitch;
                c.drawRect(x,edge,x+pitch-gap,getHeight()-edge,paint);
                if(i<filled){
                    paint.setColor(0x55ffffff);
                    c.drawRect(x,edge,x+pitch-gap,edge*1.75f,paint);
                }
            }
        }
    }
}
