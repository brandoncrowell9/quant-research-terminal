import plotly.express as px
import streamlit as st

COLORS=['#17664e','#356ba4','#b77926','#865a9d','#547c83','#b34d58','#65764a','#667085','#a06b45','#497bba']

def show(fig, height=400, percent=False, horizontal=False):
    fig.update_layout(template='plotly_white',height=height,font=dict(size=14,color='#203b32'),margin=dict(l=24,r=24,t=35,b=35),paper_bgcolor='#ffffff',plot_bgcolor='#ffffff',hoverlabel=dict(font_size=14),legend=dict(orientation='h',y=-0.22),hovermode='closest')
    fig.update_xaxes(automargin=True,gridcolor='#e5ece8',zerolinecolor='#b6c8bf')
    fig.update_yaxes(automargin=True,gridcolor='#e5ece8',zerolinecolor='#b6c8bf')
    if percent:
        if horizontal: fig.update_xaxes(tickformat='.0%')
        else: fig.update_yaxes(tickformat='.0%')
    st.plotly_chart(fig,use_container_width=True,theme=None,config={'displaylogo':False})

def trend(frame, percent=False, ylabel='Value'):
    if getattr(frame,'ndim',2)==1: frame=frame.to_frame()
    fig=px.line(frame,color_discrete_sequence=COLORS,labels={'index':'Date','value':ylabel,'variable':'Series'})
    fig.update_traces(line=dict(width=2.8))
    fig.update_layout(hovermode='x unified',legend_title_text='')
    show(fig,percent=percent)

def bars(series, ylabel='Value'):
    fig=px.bar(series,color_discrete_sequence=COLORS,labels={'index':'Period','value':ylabel,'variable':''})
    fig.update_layout(showlegend=False)
    show(fig)
