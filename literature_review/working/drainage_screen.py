import json,re,pathlib
B=pathlib.Path('/Users/mac/Desktop/FYP/FloodOpt/literature_review/working')
rows=json.loads((B/'drainage_screening_input.json').read_text())
manual={
'OA0357':'Operational pathology/maintenance of bioretention rather than computational flood modelling or intervention/control optimization.',
'OA0364':'Conference study concerns soil-moisture data/model optimization; no abstract supplied: retain for flood-relevance verification.',
'OA0370':'Abstract objective is direct discharge into Tiber and treatment-plant operation/storage; no surface flood mitigation objective.',
'OA0376':'Participatory placement for rainwater harvesting; no abstract supplied: retain to verify flood-control objective.',
'OA0409':'Micropollutant sampling optimization, not flood hydraulic design/control.',
'OA0417':'Micropollutant sampling optimization, not flood hydraulic design/control.',
'OA0432':'Pumping energy-efficiency assessment without flood or hydraulic intervention objective stated in title/abstract.',
'OA0440':'Regression estimates residential drainage infrastructure; no hydraulic flooding or intervention optimization outcome identified.',
'OA0444':'Pipe-YOLO detects drainage-pipe defects; structural inspection is outside hydraulic flooding/design/control scope.',
'OA0452':'SuDS optimization for non-potable water supply rather than flood hydraulic objective.',
'OA0458':'Optimizes sensor placement using flood observations; flood observations are inputs to monitoring design, not evaluated intervention/control.',
'OA0460':'Waterproofing/seepage-stress optimization of underground tunnels; not urban surface flood/drainage hydraulic intervention.',
'OA0462':'ML inflow forecasting for reservoir/pump operation; title/abstract does not evaluate flood-control optimization or hydraulic flood propagation.',
'OA0470':'Water-level gauge placement based on similarity/flood vulnerability; sensor-network optimization outside intervention/control scope.',
'OA0475':'Paddy-field agricultural drainage optimization for phosphorus pollution rather than urban flood hydraulics.',
'OA0478':'Acid rock drainage prevention in mine-waste management, unrelated meaning of drainage.',
'OA0481':'Hydraulic cleaning of agricultural subsurface drainage for salinity/productivity; not urban surface flooding.',
'OA0482':'Gas-field drainage gas recovery technology selection, unrelated urban flood drainage.',
'OA0483':'Biochar adsorbent/heavy-metal removal from acid mine drainage; unrelated flood hydraulics.',
'OA0484':'Agricultural drainage-water reuse and crop/soil salinity sustainability, not flood-control hydraulics.',
'OA0485':'Groundwater contaminant impact protocols for infiltration structures; no flood/control optimization evaluation.',
'OA0491':'Abstract identifies a bibliographic review in Portuguese rather than a primary computational research report.',
'OA0498':'General sensing/control technology chapter; abstract identifies overview rather than independent flood-control experiment.',
'OA0500':'Descriptive urban planning and flood-storage policy outline; no computational hydraulic/optimization study.',
'OA0501':'Abstract explicitly describes bibliographic/documentary comparison with no field measurements, hydraulic simulations or designs.',
'OA0504':'Stormwater pollutant-control facility assessment; no flood mitigation objective identified in abstract.',
'OA0508':'General overview of advanced drainage solutions and future trends; no primary computational experiment.',
'OA0514':'Discussion of flood/waterlogging/drainage standards, context rather than independent primary experiment.',
'OA0516':'PLC/optical-fiber telemetry architecture description; no evaluated hydraulic flood-control method.',
'OA0520':'Lake drainage ratio and phytoplankton/eutrophication ecology, unrelated flood hydraulic optimization.',
'OA0527':'General project-design standards/theory discussion; no computational primary evaluation.',
'OA0528':'Mosquito-larvae vector control in drainage structures, unrelated flood hydraulic control.',
'OA0531':'Rainfall/flood-origin hydrological analysis and general countermeasures, no direct hydraulic model or optimization.',
'OA0546':'Planning/design standards and key-technique discussion, not a primary evaluated hydraulic method.',
'OA0551':'Discussion of implementation effort/cost of RTC, contextual rather than primary computational evaluation.',
'OA0554':'Abstract explicitly minimizes pollutant discharge/TSS in integrated sewer-treatment control; no flood mitigation objective.',
'OA0563':'Summary of RTC planning guidelines, contextual standards rather than independent experiment.',
'OA0568':'Rainwater pollution-control planning in Ningbo; no surface flood mitigation objective.',
'OA0571':'COVID disinfection/personnel protection guidance for drainage work, unrelated flood hydraulic control.',
'OA0574':'Telemetry/water-quality monitoring, not flood hydraulic or intervention/control optimization.',
'OA0576':'Traffic pollutant retention in SuDS; water-quality treatment rather than flood hydraulic objective.',
'OA0579':'NB-IoT underground signal coverage/monitoring study; no hydraulic control method evaluated.',
'OA0584':'Pollution-based software/control architecture; abstract centers water quality and no flood objective.',
'OA0586':'Erosion-control mat/channel material hydraulics without surface flood propagation or flood intervention objective.',
'OA0589':'Abstract explicitly reviews historical waterlogging policy/control changes; context rather than primary experiment.',
'OA0593':'Radar rainfall correction method without evaluated hydraulic/control optimization; hydrological input preprocessing.',
'OA0596':'General planning/design problems and countermeasures discussion; no primary computational assessment.',
'OA0601':'Explosive sewer gas mechanisms and safety controls, unrelated flood hydraulics.',
'OA0607':'Wetlands model for pollution control, no flood-control objective in title/abstract.',
'OA0613':'Water-quality-based real-time control preliminary study; no flood mitigation objective stated.',
'OA0618':'Wetland/SuDS decision model explicitly for pollution control; no flood objective identified.',
'OA0619':'SuDS decision-support model explicitly for pollution control; no flood objective identified.',
'OA0621':'Hydrogel malodor/hydrogen-sulfide emission control, unrelated flood hydraulics.',
'OA0626':'Water-measuring equipment improvement rather than evaluated hydraulic intervention/control optimization.',
'OA0633':'Integrated planning/design chapter; no abstract to establish report type: retain for fulltext verification.',
'OA0638':'Integrated control using conceptual quality models; no abstract supplied: retain to verify flood objective.',
'OA0642':'Pollution-based drainage/sanitation control for receiving-water protection; no flood-control objective identified.',
'OA0648':'Wastewater disposal impacts on agricultural drainage/environment, no urban flood-control hydraulic objective.',
'OA0651':'Stormwater treatment BMP performance-based design; no flood mitigation objective identified.',
'OA0658':'Pollution-based multi-agent control; no flood mitigation objective identified.',
'OA0662':'Dry-weather-flow interception for pollution control, not surface flood hydraulic control.',
'OA0670':'Dataset/reproducibility archive, companion material rather than independent full research report; link to related manuscript if retrieved.',
'OA0691':'ML flash-flood hazard susceptibility mapping/feature selection rather than hydraulic propagation or flood-control optimization.',
'OA0695':'Site water-depth forecasting model; retain to verify learned hydraulic surrogate and flood relevance.',
'OA0696':'Software/code archive for in-preparation paper; companion artifact rather than independent research report.',
'OA0818':'Scenic-water-body municipal drainage pollution control, no flood hydraulic objective.',
'OA0822':'General basic-sanitation/flood-control discussion: retain fulltext to establish primary modelling status.',
'OA0823':'Lifecycle environmental assessment of pollution-control drainage systems, not flood hydraulic or intervention optimization.',
'OA0824':'Construction risk prediction for pipe network works; structural/construction safety, not surface flood hydraulics.',
'OA0825':'Conceptual health-aware framework with no primary computational experiment indicated.',
'OA0833':'Radar rainfall adjustment/runoff forecasting without hydraulic/control evaluation in abstract.',
'OA0834':'Detention tank design explicitly toward pollution control; no flood mitigation outcome identified.',
'OA0836':'Controlled social/behavioral sustainability study of drainage scheme, not computational hydraulics/design optimization.',
'OA0838':'Quality-driven sewage flow control for receiving environment; no flood mitigation objective in abstract.',
'OA0843':'Retraction notice; not an independent eligible experiment. Original related study requires retraction check.',
'OA0844':'Lightning/rainfall alarm observations, not flood hydraulic modelling or intervention/control optimization.',
'OA0845':'Archaeological National Register testing for drainage construction, unrelated flood hydraulic evaluation.',
'OA0846':'Archaeological National Register testing for drainage construction, unrelated flood hydraulic evaluation.',
'OA0847':'Structural-health monitoring of drainage infrastructure, outside hydraulic flood intervention/control scope.'}
retain_manual={'OA0364','OA0376','OA0633','OA0638','OA0695','OA0822'}
out=[]
for r in rows:
 id=r['record_id'];t=r['title'];a=r.get('abstract','') or '';s=t+' '+a;decision='seek_fulltext';reason='';basis='title_and_abstract' if a else 'title_only_abstract_missing'
 if r.get('is_retracted'):decision='exclude';reason='Metadata marks this report retracted; exclude unreliable withdrawn report.'
 elif r['type'] in ['conference-abstract','dataset','software']:decision='exclude';reason='Not a full research report: indexed type '+r['type']+'; contextual/companion artifact only.'
 elif r.get('language') not in [None,'en']:decision='exclude';reason='Indexed report language '+r['language']+' does not meet English full-report eligibility; language metadata is basis and can be revisited if English fulltext found.'
 elif r['type']=='review' or re.search(r'\breview\b|research progress|research advances|present situation and development trend',t,re.I):decision='exclude';reason='Review/overview rather than independent primary research; retain as context/citation-discovery source.'
 elif id in manual:decision='seek_fulltext' if id in retain_manual else 'exclude';reason=manual[id]
 elif re.search(r'polymer flooding|water.flooding.*(?:production|reservoir)|oil reservoir|alkaline.surfactant|CO.?2 flooding|petroleum reservoir|graded.viscosity',t,re.I):decision='exclude';reason='Flooding denotes petroleum recovery/geological injection rather than hydraulic surface flooding.'
 elif re.search(r'sensor(?:s)? network|monitoring network|monitoring strategies|drainage monitoring|water level gauge placement',t,re.I):decision='exclude';reason='Monitoring/sensor-network placement or communication optimization rather than evaluated flood hydraulic intervention/control.'
 elif re.search(r'pollution|water quality|quality.oriented|combined sewer overflow|neuro.evolution',t,re.I) and not re.search(r'flood|inundat|waterlog|surcharg|hydraulic|drainage capacity',a+' '+t,re.I):decision='exclude';reason='Reported objective is water quality/CSO control without stated surface flooding, hydraulic or flood intervention objective.'
 if not reason:
  if re.search(r'coupl|sewer.surface|1D.2D|1.D.*2.D',s,re.I):reason='Potentially eligible surface/sewer hydraulic coupling or integrated flood-model evaluation; seek methods/results to establish full eligibility.'
  elif re.search(r'flood|inundat|waterlog',s,re.I):reason='Title/abstract identifies urban flood/waterlogging modelling, intervention design or control; seek full report to assess hydraulic representation and evaluated outcomes.'
  elif re.search(r'optim|control|sustainable drainage|stormwater',s,re.I):reason='Potentially eligible drainage hydraulic/design/control research; available title/abstract does not establish exclusion, so verify flood objective and primary results in fulltext.'
  else:reason='Potential scope uncertain from supplied metadata; retain conservatively for fulltext verification rather than infer ineligibility.'
 out.append(dict(record_id=id,title=t,decision=decision,reason=reason,basis=basis,abstract_present=bool(a),abstract_screening_excerpt=a[:350],screening_stage='title_abstract',reviewer='AI-assisted specialist review; single process, no independent double screening'))
(B/'drainage_screening_decisions.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
from collections import Counter
print(len(out),Counter(r['decision'] for r in out))
