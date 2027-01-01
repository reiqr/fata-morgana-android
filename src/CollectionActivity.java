package org.github.krkr2;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.*;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import android.util.TypedValue;
import java.io.*;
import java.util.Arrays;
import java.util.List;

public final class CollectionActivity extends Activity {
    private static final int GOLD=0xffd0ac75, IVORY=0xfff2e7d6;
    private boolean preparing;
    private int pending=-1;
    private boolean resumed;
    private Shelf shelf;
    static void immersive(Activity activity){
        activity.getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_FULLSCREEN|
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|
            View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        immersive(this);
        shelf=new Shelf();
        setContentView(shelf);
    }
    @Override public void onWindowFocusChanged(boolean focus){super.onWindowFocusChanged(focus);if(focus)immersive(this);}
    @Override public void onResume(){super.onResume();resumed=true;shelf.invalidate();startPending();}
    @Override public void onPause(){resumed=false;super.onPause();}
    @Override public void onBackPressed(){if(!preparing)super.onBackPressed();}
    private void showInfo(){
        new AlertDialog.Builder(this).setTitle("游玩说明")
            .setMessage("首次进入时自动准备资源。各作品的存档与设置独立，金色菱形标记上次打开的作品。\n\n轻触推进文字，返回键隐藏或恢复对话框。等文字显示完毕，用右侧的「存档」「读档」「设置」。窄屏可从右上角「菜单」打开。\n\n长按右下角快进会跳过未读文字，松开停止。部分演出不可跳过。\n\n切换前请先存档，再点右上角返回选集。有标题菜单的作品可从标题读档，其余作品请在进入正文后读档。建议先读完本篇，再游玩外传与番外。")
            .setPositiveButton("知道了",null).show();
    }
    private void select(int i){
        if(preparing)return;
        preparing=true;
        shelf.setKeepScreenOn(true);
        shelf.progress=0;shelf.selected=i;shelf.invalidate();
        for(int j=0;j<shelf.getChildCount();j++)shelf.getChildAt(j).setEnabled(false);
        new Thread(()->{
            try{
                Library.prepare(this,i,p->runOnUiThread(()->{shelf.progress=p;shelf.invalidate();}));
                runOnUiThread(()->{pending=i;startPending();});
            }catch(IOException e){
                runOnUiThread(()->{
                    if(isFinishing()||isDestroyed())return;
                    done();
                    new AlertDialog.Builder(this).setTitle("资源准备失败").setMessage(e.getMessage()).setPositiveButton("返回",null).show();
                });
            }
        },"Prepare-"+Library.ID[i]).start();
    }
    private void done(){
        preparing=false;
        shelf.setKeepScreenOn(false);
        for(int j=0;j<shelf.getChildCount();j++)shelf.getChildAt(j).setEnabled(true);
        shelf.invalidate();
    }
    private void startPending(){
        if(!resumed || pending<0 || isFinishing())return;
        int i=pending;pending=-1;
        getPreferences(0).edit().putInt("last",i).apply();
        startActivity(new Intent(this,GameActivity.class).putExtra("title",Library.ID[i]));
        done();
    }
    private class Shelf extends ViewGroup {
        final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
        final Bitmap cover;
        final String[] sub={"THE HOUSE IN FATA MORGANA","A REQUIEM FOR INNOCENCE"};
        final Typeface serif=Typeface.create("serif",Typeface.NORMAL);
        final String[] ord={"I","II","III","IV","V"};
        int progress,selected;
        float u,x,w,top;
        final int[] pos=new int[Library.ID.length];
        final boolean[] present=new boolean[Library.ID.length];
        final int primary,extras;
        Shelf(){
            super(CollectionActivity.this);
            List<String> assets;
            try(InputStream s=getAssets().open("cover.jpg")){
                cover=BitmapFactory.decodeStream(s);
                assets=Arrays.asList(getAssets().list(""));
            }
            catch(IOException e){throw new IllegalStateException(e);}
            int major=0,minor=0;
            for(int i=0;i<present.length;i++){
                present[i]=assets.contains(Library.ID[i]+".lst");
                if(!present[i])continue;
                if(i<2)pos[i]=56+93*major++;
                else pos[i]=123+93*major+65*minor++;
            }
            primary=major;extras=minor;
            setWillNotDraw(false);
            setBackgroundColor(0xff0f0c12);
            for(int i=0;i<=7;i++){
                final int item=i;
                View v=new View(getContext()){
                    @Override protected void drawableStateChanged(){super.drawableStateChanged();Shelf.this.invalidate();}
                };
                v.setContentDescription(i==7?"游玩说明":Library.NAME[i]);
                // Keep original IDs for save directories and the last-played marker.
                if(i<7&&!present[i])v.setVisibility(GONE);
                v.setFocusable(true);
                v.setOnClickListener(view->{if(item==7)showInfo();else select(item);});
                addView(v);
            }
        }
        @Override protected void onMeasure(int width,int height){
            int cw=MeasureSpec.getSize(width),ch=MeasureSpec.getSize(height);
            setMeasuredDimension(cw,ch);
            u=Math.min(ch/720f,cw/1080f);
            int block=93*primary+(extras>0?67+65*extras:0);
            w=Math.min(440*u,cw*.305f);x=cw-w-Math.min(cw*.045f,68*u);
            top=(ch-(122+block)*u)/2;
            for(int i=0;i<8;i++)getChildAt(i).measure(MeasureSpec.makeMeasureSpec((int)(i==7?165*u:w),MeasureSpec.EXACTLY),
               MeasureSpec.makeMeasureSpec((int)((i==7?62:i<2?92:65)*u),MeasureSpec.EXACTLY));
        }
        @Override protected void onLayout(boolean changed,int l,int t,int r,int b){
            for(int i=0;i<8;i++){
                int left=(int)(i==7?36*u:x), y=(int)(i==7?getHeight()-92*u:top+pos[i]*u);
                View v=getChildAt(i);v.layout(left,y,left+v.getMeasuredWidth(),y+v.getMeasuredHeight());
            }
        }
        void label(Canvas c,String s,float xx,float yy,float size,int color,Paint.Align align,float spacing){
            p.setColor(color);p.setTextSize(size*u);p.setTextAlign(align);p.setLetterSpacing(spacing);
            p.setTypeface(serif);
            c.drawText(s,xx,yy-(p.ascent()+p.descent())/2,p);
        }
        void line(Canvas c,float a,float b,float y,int color){
            p.setStrokeWidth(Math.max(1,u));p.setColor(color);c.drawLine(a,y,b,y,p);
        }
        void diamond(Canvas c,float cx,float cy,float radius,int color){
            c.save();c.rotate(45,cx,cy);p.setColor(color);c.drawRect(cx-radius,cy-radius,cx+radius,cy+radius,p);c.restore();
        }
        @Override protected void onDraw(Canvas c){
            float width=getWidth(),height=getHeight();
            float aw=Math.min(x-12*u,height*1.37f),ah=aw*.75f;
            float yy=(height-ah)*.5f;
            p.setColor(Color.WHITE);
            c.drawBitmap(cover,null,new RectF(0,yy,aw,yy+ah),p);
            p.setShader(new LinearGradient(0,yy,0,yy+ah,new int[]{0xff0f0c12,0x000f0c12,0x000f0c12,0xff0f0c12},
                new float[]{0,.10f,.76f,1},Shader.TileMode.CLAMP));
            c.drawRect(0,0,width,height,p);
            p.setShader(new LinearGradient(aw*.77f,0,aw+.1f,0,0x000f0c12,0xff0f0c12,Shader.TileMode.CLAMP));
            c.drawRect(0,0,width,height,p);
            p.setShader(new RadialGradient(x+w*.65f,height*.18f,w*1.17f,0x66803d42,0x0010070f,Shader.TileMode.CLAMP));
            c.drawRect(0,0,width,height,p);p.setShader(null);
            float divider=top+(59+93*primary)*u;
            if(primary>0)line(c,x,x+w,top+50*u,0xb9cca271);
            line(c,x,x+w,divider,0xb9cca271);
            int last=getPreferences(0).getInt("last",-1);
            for(int i=0;i<7;i++){
                if(!present[i])continue;
                View v=getChildAt(i);float cy=(v.getTop()+v.getBottom())/2f;
                if(v.isPressed()||v.isFocused()||preparing&&i==selected){
                    p.setColor(0x40cd9d80);c.drawRect(x,v.getTop(),x+w,v.getBottom(),p);
                }
                if(i<2){
                    label(c,i==0?"本篇":"纯真的安魂曲",x+16*u,cy-13*u,32,IVORY,Paint.Align.LEFT,.075f);
                    label(c,sub[i],x+17*u,cy+21*u,Math.min(13,w/u/24),GOLD,Paint.Align.LEFT,.09f);
                    if(i==0&&primary==2)line(c,x+14*u,x+w-14*u,cy+46*u,0x488d735c);
                    if(i==1)label(c,"FD",x+w-18*u,cy-12*u,17,GOLD,Paint.Align.RIGHT,.07f);
                }else{
                    label(c,ord[i-2],x+29*u,cy,19,GOLD,Paint.Align.CENTER,.04f);
                    label(c,Library.NAME[i],x+64*u,cy,25,IVORY,Paint.Align.LEFT,.055f);
                    line(c,x+10*u,x+w-10*u,v.getBottom(),0x4a96795e);
                }
                if(last==i)diamond(c,x-11*u,cy,4*u,GOLD);
            }
            if(extras>0){
                float y=divider+36*u;
                label(c,"番  外",x+w/2,y,19,GOLD,Paint.Align.CENTER,.15f);
                line(c,x+12*u,x+w/2-55*u,y,0x7ba88563);
                line(c,x+w/2+55*u,x+w-12*u,y,0x7ba88563);
                diamond(c,x+w/2-55*u,y,2.7f*u,GOLD);diamond(c,x+w/2+55*u,y,2.7f*u,GOLD);
            }
            if(preparing){
                label(c,"正在准备  ·  "+Library.NAME[selected]+"   "+progress+"%",48*u,height-75*u,22,IVORY,Paint.Align.LEFT,.04f);
                line(c,49*u,409*u,height-46*u,0x66634f42);
                line(c,49*u,49*u+3.6f*progress*u,height-46*u,GOLD);
            }else{
                diamond(c,57*u,height-61*u,4*u,GOLD);
                label(c,"游玩说明",76*u,height-61*u,20,IVORY,Paint.Align.LEFT,.08f);
            }
        }
    }
}
