(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const API_BASE = (window.PARAKH_API_BASE || "").replace(/\/+$/, "");

  // Basic Utils
  function toast(msg, ok = true) {
    const t = $("toast");
    if (!t) return;
    t.textContent = msg;
    t.className = "toast show " + (ok ? "ok" : "err");
    setTimeout(() => t.classList.remove("show"), 3200);
  }

  const LEVEL_COLORS = { low: "#34d399", medium: "#fbbf24", high: "#fb923c", critical: "#f87171" };
  const CIRC = 414.69;

  // Tab Navigation
  document.querySelectorAll(".topnav a").forEach(link => {
    if (link.id && link.id.startsWith("nav-")) {
      link.addEventListener("click", (e) => {
        e.preventDefault();
        document.querySelectorAll(".topnav a").forEach(l => l.classList.remove("active"));
        link.classList.add("active");
        const target = link.id.replace("nav-", "tab-");
        document.querySelectorAll(".tab-content").forEach(c => c.classList.add("hidden"));
        const targetEl = $(target);
        if (targetEl) targetEl.classList.remove("hidden");
      });
    }
  });

  // UI Updaters
  function resetDashboard() {
    if ($("resultEmpty")) $("resultEmpty").classList.remove("hidden");
    if ($("riskArea")) $("riskArea").classList.add("hidden");
    if ($("attackTypeBadge")) $("attackTypeBadge").classList.add("hidden");
    if ($("narrativePanel")) $("narrativePanel").classList.add("hidden");
    if ($("interventionPanel")) $("interventionPanel").classList.add("hidden");
    if ($("techDetailsSection")) $("techDetailsSection").classList.add("hidden");
    if ($("evidenceGrid")) $("evidenceGrid").classList.add("hidden");
    if ($("expPanel")) $("expPanel").classList.add("hidden");
    
    if ($("summaryContent")) $("summaryContent").classList.add("hidden");
    if ($("summaryEmpty")) $("summaryEmpty").classList.remove("hidden");
  }

  // Reset Demo Button Event Listener
  const resetBtn = $("resetDemoBtn");
  if (resetBtn) {
    resetBtn.addEventListener("click", async () => {
      try {
        const res = await fetch(API_BASE + "/api/demo/reset", { method: "POST" });
        if (res.ok) {
          resetDashboard();
          stopLiveMic();
          toast("Demo state and transient sessions reset successfully!", true);
        } else {
          toast("Reset failed on server", false);
        }
      } catch (err) {
        toast("Reset error: " + err.message, false);
      }
    });
  }

  function renderDashboard(score, level, attackType, actionReq, evidence, summaryData) {
    if ($("resultEmpty")) $("resultEmpty").classList.add("hidden");
    if ($("riskArea")) $("riskArea").classList.remove("hidden");
    
    // Risk Gauge
    const safeScore = Math.max(0, Math.min(100, Math.round(score || 0)));
    const safeLevel = (level || "low").toLowerCase();
    const color = LEVEL_COLORS[safeLevel] || "#34d399";
    
    const fill = $("gaugeFill");
    if (fill) {
      const dash = (safeScore / 100) * CIRC;
      fill.style.strokeDashoffset = CIRC - dash;
      fill.style.stroke = color;
    }
    if ($("scoreVal")) $("scoreVal").textContent = safeScore;
    if ($("levelText")) {
      $("levelText").textContent = safeLevel.toUpperCase();
      $("levelText").style.color = color;
    }
    if ($("verdictMsg")) {
      const msgs = {
        low: "Authentic voice signals — standard monitoring active.",
        medium: "Mild anomalies detected — secondary checks recommended.",
        high: "Elevated risk — potential synthetic voice or coercion.",
        critical: "CRITICAL THREAT — high-confidence impersonation or scam detected."
      };
      $("verdictMsg").textContent = msgs[safeLevel] || "Analysis complete.";
    }
    
    // Attack Type & Secondary Indicators
    const atk = attackType || "GENUINE_CALL";
    if ($("attackTypeBadge")) {
      $("attackTypeBadge").classList.remove("hidden");
      
      let secHtml = "";
      if (evidence && evidence.secondary_indicators && evidence.secondary_indicators.length > 0) {
        secHtml = `<div style="margin-top:4px; font-size:10px; color:var(--text-3); font-weight:600;">INDICATORS: ${evidence.secondary_indicators.join(" • ")}</div>`;
      }
      
      $("attackTypeBadge").innerHTML = `
        <div style="text-align:right;">
          <span style="padding: 6px 12px; border-radius: 6px; background: ${color}20; color: ${color}; font-size: 11.5px; font-weight: 800; border: 1px solid ${color}40; display:inline-block;">
            ATTACK TYPE: ${atk.replace(/_/g, " ")}
          </span>
          ${secHtml}
        </div>
      `;
    }

    // Judge-Friendly Executive Narrative Summary
    if ($("narrativePanel")) {
      $("narrativePanel").classList.remove("hidden");
      
      // 1. What Happened
      let whatText = "A normal call session was analyzed.";
      if (atk && atk !== "GENUINE_CALL") {
        if (atk === "DIGITAL_ARREST") {
          whatText = "Coercive law-enforcement impersonation detected demanding instant financial settlement under threat of arrest.";
        } else if (atk === "BANK_OFFICER_IMPERSONATION" || atk === "OTP_CREDENTIAL_SCAM") {
          whatText = "Fraudulent authority call claiming bank affiliation demanding sensitive OTP credentials.";
        } else if (atk === "EXECUTIVE_IMPERSONATION") {
          whatText = "High-pressure executive impersonation requesting unauthorized urgent funds transfer.";
        } else if (atk === "VOICE_CLONE_SOCIAL_ENGINEERING" || atk === "VOICE_CLONING") {
          whatText = "AI-generated synthetic voice clone detected attempting identity spoofing.";
        } else if (atk === "HUMAN_IMPERSONATION") {
          whatText = "Human speaker claiming an enrolled identity, but biometric voiceprint mismatched.";
        } else {
          whatText = `Elevated risk signals detected during voice interaction (${atk.replace(/_/g, ' ')}).`;
        }
      } else if (safeLevel === "low") {
        whatText = "Authentic voice verification passed. Caller biometric matches enrolled voiceprint with natural acoustic prosody.";
      } else {
        whatText = `Elevated risk signals detected during voice interaction (Level: ${safeLevel.toUpperCase()}).`;
      }
      if ($("narrativeWhat")) $("narrativeWhat").textContent = whatText;

      // 2. Why Suspicious
      let whyText = "Voice frequency, jitter, shimmer, and speaker verification match legitimate user baseline.";
      if (safeLevel !== "low" || (atk && atk !== "GENUINE_CALL")) {
        const reasons = [];
        const dfSpoof = evidence && evidence.deepfake && (evidence.deepfake.smoothed_spoof_score ?? evidence.deepfake.spoof_score ?? evidence.deepfake.score);
        if (dfSpoof !== undefined && dfSpoof >= 0.35) reasons.push(`synthetic speech artifacts detected by AASIST-L (${(dfSpoof*100).toFixed(0)}% spoof)`);
        if (evidence && evidence.speaker && !evidence.speaker.is_match && evidence.speaker.claimed_speaker_id && evidence.speaker.claimed_speaker_id !== "UNKNOWN") {
          reasons.push("claimed identity biometric mismatch");
        }
        if (evidence && evidence.secondary_indicators && evidence.secondary_indicators.length > 0) reasons.push(evidence.secondary_indicators.join(", ").toLowerCase());
        if (evidence && evidence.explanations && evidence.explanations.length > 0) reasons.push(evidence.explanations[0]);
        whyText = reasons.length > 0 ? reasons.slice(0, 3).join("; ") + "." : "Elevated acoustic and conversational anomaly flags.";
      }
      if ($("narrativeWhy")) $("narrativeWhy").textContent = whyText;

      // 3. What to do
      let actionAdvisory = "Continue with normal caution.";
      if (safeLevel === "critical" || actionReq === "block") {
        actionAdvisory = "DO NOT execute the requested action. Independent secondary verification required across out-of-band channel.";
      } else if (safeLevel === "high" || actionReq === "verify") {
        actionAdvisory = "Hold action. Require step-up biometric or OTP confirmation before proceeding.";
      } else if (safeLevel === "medium" || actionReq === "coach") {
        actionAdvisory = "Display security advisory and verify caller identity.";
      }
      if ($("narrativeAction")) $("narrativeAction").textContent = actionAdvisory;
    }

    // Intervention
    if ($("interventionPanel")) $("interventionPanel").classList.remove("hidden");
    const intv = $("interventionState");
    if (intv) {
      intv.className = "banner " + (safeLevel === "low" ? "good" : safeLevel === "medium" ? "warn" : "danger");
      let intvText = "Continue with normal caution.";
      if (actionReq === "block" || safeLevel === "critical") {
        intvText = "CRITICAL: Do not execute the requested action until identity is independently verified.";
      } else if (actionReq === "verify" || safeLevel === "high") {
        intvText = "HIGH: Secondary verification required before executing this action.";
      } else if (actionReq === "coach" || safeLevel === "medium") {
        intvText = "MEDIUM: Verify the caller before sharing sensitive information.";
      }
      intv.textContent = intvText;
    }

    // Technical Deep Dive Section
    if ($("techDetailsSection")) $("techDetailsSection").classList.remove("hidden");
    if ($("evidenceGrid")) $("evidenceGrid").classList.remove("hidden");
    
    // Voice Authenticity (AASIST-L)
    const v = (evidence && evidence.deepfake) || {};
    let vText = "LOW synthetic evidence";
    let vColor = "#34d399";
    let vPct = 5;
    const spoofVal = v.smoothed_spoof_score !== undefined ? v.smoothed_spoof_score : (v.spoof_score !== undefined ? v.spoof_score : v.score);
    if (spoofVal !== undefined && spoofVal !== null) {
      vPct = Math.max(1, Math.round(spoofVal * 100));
      if (spoofVal >= 0.50) {
        vText = "HIGH synthetic evidence (" + vPct + "% spoof)";
        vColor = "#f87171";
      } else if (spoofVal >= 0.20) {
        vText = "MEDIUM synthetic evidence (" + vPct + "% spoof)";
        vColor = "#fbbf24";
      } else {
        vText = "GENUINE human speech (" + (100 - vPct) + "% authentic)";
        vColor = "#34d399";
      }
    } else if (v.detector_status === "skipped_silence") {
      vText = "Speech Inactive / Silence";
      vColor = "var(--text-3)";
      vPct = 0;
    } else {
      vText = "Analyzing... (Warming up)";
      vColor = "var(--text-3)";
      vPct = 20;
    }
    if ($("vAuthText")) {
      $("vAuthText").textContent = vText;
      $("vAuthText").style.color = vColor;
    }
    if ($("vAuthBar")) {
      $("vAuthBar").style.width = vPct + "%";
      $("vAuthBar").style.background = vColor;
    }
    if ($("vAuthIcon")) {
      $("vAuthIcon").innerHTML = spoofVal >= 0.50 ? "&#10071;" : (spoofVal !== undefined ? "&#9989;" : "&#8987;");
    }

    // Speaker Verification (ECAPA-TDNN)
    const spk = (evidence && evidence.speaker) || {};
    let sText = "Speaker verification inactive — Caller UNKNOWN";
    let sColor = "var(--text-3)";
    let sPct = 0;
    let sIcon = "&#8505;";
    
    const claimedId = spk.claimed_speaker_id || spk.claimed_id;
    const simScore = spk.cosine_similarity !== undefined && spk.cosine_similarity !== null ? spk.cosine_similarity : spk.match_score;
    const isMatch = spk.is_match !== undefined ? spk.is_match : spk.verified;
    const thresh = spk.verification_threshold || spk.threshold || 0.65;
    
    if (claimedId && claimedId !== "UNKNOWN" && claimedId !== "NONE") {
      if (simScore !== undefined && simScore !== null) {
        sPct = Math.max(0, Math.min(100, Math.round(simScore * 100)));
        if (isMatch) {
          sText = `VERIFIED: ${claimedId} (${sPct}% match)`;
          sColor = "#34d399";
          sIcon = "&#9989;";
        } else {
          sText = `MISMATCH: ${claimedId} (${sPct}% match vs ${(thresh*100).toFixed(0)}% req)`;
          sColor = "#f87171";
          sIcon = "&#10060;";
        }
      } else {
        sText = `Enrolled Profile (${claimedId}) — Waiting for audio...`;
        sColor = "var(--text-3)";
        sPct = 0;
        sIcon = "&#8987;";
      }
    } else {
      sText = "Speaker verification inactive — Caller UNKNOWN";
      sColor = "var(--text-3)";
      sPct = 0;
      sIcon = "&#8505;";
    }
    if ($("spkText")) {
      $("spkText").textContent = sText;
      $("spkText").style.color = sColor;
    }
    if ($("spkBar")) {
      $("spkBar").style.width = sPct + "%";
      $("spkBar").style.background = sColor;
    }
    if ($("spkIcon")) {
      $("spkIcon").innerHTML = sIcon;
    }

    // Prosody & Spectral Indicators
    const pros = (evidence && evidence.prosody) || {};
    const spec = (evidence && evidence.spectral) || {};
    if ($("prosodyText")) {
      const items = [];
      const pitch = pros.f0_mean_hz !== undefined ? pros.f0_mean_hz : pros.pitch_hz;
      if (pitch !== undefined && pitch !== null && pitch > 0) {
        items.push(`<span style="background: var(--surface-3); padding: 4px 8px; border-radius: 4px;">Pitch: <b>${pitch.toFixed(1)} Hz</b></span>`);
      }
      const jitter = pros.jitter_local !== undefined ? pros.jitter_local : pros.jitter;
      if (jitter !== undefined && jitter !== null) {
        items.push(`<span style="background: var(--surface-3); padding: 4px 8px; border-radius: 4px;">Jitter: <b>${(jitter * 100).toFixed(1)}%</b></span>`);
      }
      const shimmer = pros.shimmer_local !== undefined ? pros.shimmer_local : pros.shimmer;
      if (shimmer !== undefined && shimmer !== null) {
        items.push(`<span style="background: var(--surface-3); padding: 4px 8px; border-radius: 4px;">Shimmer: <b>${(shimmer * 100).toFixed(1)}%</b></span>`);
      }
      const spkRate = pros.speaking_rate_syllables_per_sec !== undefined ? pros.speaking_rate_syllables_per_sec : pros.speaking_rate;
      if (spkRate !== undefined && spkRate !== null && spkRate > 0) {
        items.push(`<span style="background: var(--surface-3); padding: 4px 8px; border-radius: 4px;">Speaking Rate: <b>${spkRate.toFixed(1)} syl/s</b></span>`);
      }
      const centroid = spec.spectral_centroid_hz !== undefined ? spec.spectral_centroid_hz : spec.spectral_centroid;
      if (centroid !== undefined && centroid !== null && centroid > 0) {
        items.push(`<span style="background: var(--surface-3); padding: 4px 8px; border-radius: 4px;">Centroid: <b>${centroid.toFixed(0)} Hz</b></span>`);
      }
      const rolloff = spec.spectral_rolloff_hz !== undefined ? spec.spectral_rolloff_hz : (spec.rolloff_hz !== undefined ? spec.rolloff_hz : spec.spectral_rolloff);
      if (rolloff !== undefined && rolloff !== null && rolloff > 0) {
        items.push(`<span style="background: var(--surface-3); padding: 4px 8px; border-radius: 4px;">Rolloff: <b>${rolloff.toFixed(0)} Hz</b></span>`);
      }
      
      if (items.length > 0) {
        $("prosodyText").innerHTML = items.join(" ");
      } else {
        $("prosodyText").textContent = "Acoustic baseline: normal conversational range.";
      }
    }
    // Transcript & Context Area
    if ($("transcriptArea")) {
      const hasTranscript = evidence && evidence.transcript;
      if (hasTranscript) {
        $("transcriptArea").classList.remove("hidden");
        $("asrTranscriptText").textContent = evidence.transcript;
        if ($("asrStatusBadge")) {
          const st = evidence.transcript_status || "READY";
          $("asrStatusBadge").textContent = st;
          if (st === "TRANSCRIBED") {
            $("asrStatusBadge").style.color = "var(--green)";
            $("asrStatusBadge").style.background = "var(--green-bg, #064e3b)";
          }
        }
        // Extract context tags from evidence
        if ($("asrContextTags")) {
           const tags = [];
           if (evidence.explanations) {
             evidence.explanations.forEach(e => {
               if (e.includes("NLP cues:")) {
                  const cues = e.replace("Detected NLP cues: ", "").split(",").map(c => c.trim());
                  cues.forEach(c => {
                    let cColor = "var(--text-2)";
                    let bg = "var(--surface-3)";
                    if (c === "pressure" || c === "coercion" || c === "fear") { cColor = "#f87171"; bg = "#7f1d1d40"; }
                    if (c === "payment_demand" || c === "money_transfer") { cColor = "#fbbf24"; bg = "#78350f40"; }
                    if (c === "authority" || c === "urgency") { cColor = "#60a5fa"; bg = "#1e3a8a40"; }
                    tags.push(`<span style="padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; color: ${cColor}; background: ${bg};">${c.toUpperCase().replace(/_/g, " ")}</span>`);
                  });
               }
             });
           }
           if (tags.length > 0) {
              $("asrContextTags").innerHTML = tags.join("");
           } else {
              $("asrContextTags").innerHTML = "";
           }
        }
      }
    }

    // Explanations (Why this was flagged)
    if ($("expPanel")) {
      const exps = (evidence && evidence.explanations) || [];
      if (exps.length > 0) {
        $("expPanel").classList.remove("hidden");
        if ($("expList")) {
          $("expList").innerHTML = exps.map(e => `<li style="margin-bottom: 8px; display:flex; align-items:flex-start; gap:8px;"><span style="color:${color}; font-weight:bold;">•</span><span>${e}</span></li>`).join("");
        }
      } else {
        $("expPanel").classList.add("hidden");
      }
    }

    // Summary
    if (summaryData) {
      if ($("summaryEmpty")) $("summaryEmpty").classList.add("hidden");
      if ($("summaryContent")) $("summaryContent").classList.remove("hidden");
      if ($("sumSessionId")) $("sumSessionId").textContent = summaryData.session_id || "SES-LOCAL";
      if ($("sumInputType")) $("sumInputType").textContent = summaryData.input_type || "Live";
      if ($("sumTimestamp")) $("sumTimestamp").textContent = new Date().toLocaleTimeString();
      if ($("sumStatus")) $("sumStatus").textContent = "Processed (" + safeLevel.toUpperCase() + ")";
    }
  }

  // Live Microphone logic
  let ws = null;
  let audioCtx = null;
  let micStream = null;
  let sessionId = null;
  let visualizerAnim = null;
  let timerInterval = null;
  let elapsedSeconds = 0;

  async function startLiveMic() {
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error("Microphone API not supported in this browser");
      }
      
      $("micMeta").textContent = "Requesting microphone permission...";
      micStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      
      $("micMeta").textContent = "Initializing voice session...";
      const sessionRes = await fetch(API_BASE + "/api/session/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          caller_id: "live_mic",
          callee_id: "parakh_system",
          claimed_speaker_id: "SPK-4401",
          channel: "telecom_voip"
        })
      });
      if (!sessionRes.ok) throw new Error("Could not start audio session on backend");
      const sessionData = await sessionRes.json();
      sessionId = sessionData.session_id;

      // Start Websocket
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      const host = window.location.host || "localhost:8000";
      const wsUrl = `${protocol}//${host}${sessionData.ws_stream_url}`;
      
      $("micMeta").textContent = "Connecting WebSocket stream...";
      ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        $("wsStatus").textContent = "Connected";
        $("wsStatus").style.color = "var(--green)";
        $("micStartBtn").classList.add("hidden");
        $("micStopBtn").classList.remove("hidden");
        $("micInactiveMsg").classList.add("hidden");
        $("micCanvas").classList.remove("hidden");
        $("micMeta").textContent = "Streaming audio (16kHz PCM)...";
        
        // Start timer
        elapsedSeconds = 0;
        clearInterval(timerInterval);
        timerInterval = setInterval(() => {
          elapsedSeconds++;
          const m = String(Math.floor(elapsedSeconds / 60)).padStart(2, "0");
          const s = String(elapsedSeconds % 60).padStart(2, "0");
          if ($("micTime")) $("micTime").textContent = `${m}:${s}`;
        }, 1000);
        
        // Start Audio Capture via AudioWorklet
        audioCtx = new AudioContext({ sampleRate: 16000 });
        audioCtx.audioWorklet.addModule("js/audio-processor.js").then(() => {
          const source = audioCtx.createMediaStreamSource(micStream);
          const worklet = new AudioWorkletNode(audioCtx, "audio-capture-processor");
          worklet.port.onmessage = (e) => {
            if (ws && ws.readyState === WebSocket.OPEN) {
              ws.send(e.data); // send Int16Array buffer
            }
          };
          source.connect(worklet);
          worklet.connect(audioCtx.destination);
        }).catch(e => {
          toast("AudioWorklet warning: " + e.message, false);
        });

        drawVisualizer();
      };

      ws.onmessage = (e) => {
        try {
          const msg = JSON.parse(e.data);
          if (msg.type === "telemetry" || msg.type === "telemetry_frame") {
            const attackType = (msg.attack_classification && msg.attack_classification.primary_attack_type) || msg.threat_state || "";
            const secondary = (msg.attack_classification && msg.attack_classification.secondary_indicators) || [];
            const explanations = msg.explanations || (msg.alert && msg.alert.triggered ? [msg.alert.message_en] : []);
            
            renderDashboard(
              msg.instant_risk_score,
              msg.instant_risk_level,
              attackType,
              msg.action || (msg.alert ? msg.alert.action : "allow"),
              {
                deepfake: msg.deepfake,
                speaker: msg.speaker,
                prosody: msg.prosody,
                spectral: msg.spectral,
                secondary_indicators: secondary,
                explanations: explanations,
                transcript: msg.transcript,
                transcript_status: msg.transcript_status
              },
              { session_id: sessionId || msg.session_id, input_type: "Live Microphone" }
            );
          }
        } catch (err) {
          console.warn("WebSocket parse error:", err);
        }
      };

      ws.onerror = (err) => {
        $("wsStatus").textContent = "WebSocket Error";
        $("wsStatus").style.color = "var(--red)";
      };

      ws.onclose = () => stopLiveMic();
    } catch (err) {
      toast("Microphone / Session error: " + err.message, false);
      if ($("micMeta")) $("micMeta").textContent = "Error: " + err.message;
      stopLiveMic();
    }
  }

  function stopLiveMic() {
    if (ws) {
      try { ws.close(); } catch(e) {}
      ws = null;
    }
    if (audioCtx) {
      try { audioCtx.close(); } catch(e) {}
      audioCtx = null;
    }
    if (micStream) {
      micStream.getTracks().forEach(t => t.stop());
      micStream = null;
    }
    clearInterval(timerInterval);
    timerInterval = null;
    
    if ($("wsStatus")) {
      $("wsStatus").textContent = "Disconnected";
      $("wsStatus").style.color = "var(--text-3)";
    }
    if ($("micStartBtn")) $("micStartBtn").classList.remove("hidden");
    if ($("micStopBtn")) $("micStopBtn").classList.add("hidden");
    if ($("micInactiveMsg")) $("micInactiveMsg").classList.remove("hidden");
    if ($("micCanvas")) $("micCanvas").classList.add("hidden");
    if ($("micMeta")) $("micMeta").textContent = "Microphone stopped.";
    if (visualizerAnim) cancelAnimationFrame(visualizerAnim);
  }

  if ($("micStartBtn")) $("micStartBtn").addEventListener("click", startLiveMic);
  if ($("micStopBtn")) $("micStopBtn").addEventListener("click", stopLiveMic);

  function drawVisualizer() {
    const canvas = $("micCanvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let phase = 0;
    const draw = () => {
      visualizerAnim = requestAnimationFrame(draw);
      ctx.fillStyle = "#111424";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = "#4f7cff";
      ctx.beginPath();
      const sliceWidth = canvas.width / 80;
      let x = 0;
      phase += 0.05;
      for (let i = 0; i < 80; i++) {
        const v = Math.sin(i * 0.15 + phase) * 0.35 + (Math.random() * 0.15);
        const y = (v * canvas.height / 2) + (canvas.height / 2);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
        x += sliceWidth;
      }
      ctx.stroke();
    };
    draw();
  }

  // Upload Logic
  if ($("uploadAudioFile")) {
    $("uploadAudioFile").addEventListener("change", (e) => {
      if (e.target.files && e.target.files.length > 0) {
        const f = e.target.files[0];
        $("uploadFileLabel").textContent = f.name;
        $("uploadFileMeta").textContent = `${f.name} (${(f.size / 1024 / 1024).toFixed(2)} MB)`;
        if ($("uploadAudioBtn")) $("uploadAudioBtn").disabled = false;
      }
    });
  }

  if ($("uploadAudioBtn")) {
    $("uploadAudioBtn").addEventListener("click", async () => {
      const fileInput = $("uploadAudioFile");
      const file = fileInput && fileInput.files && fileInput.files[0];
      if (!file) {
        toast("Please select an audio file first.", false);
        return;
      }
      
      $("uploadAudioBtn").disabled = true;
      $("uploadStatus").textContent = "Uploading and analyzing voice signals...";
      $("uploadStatus").style.color = "var(--accent)";
      
      const fd = new FormData();
      fd.append("file", file);
      
      try {
        const res = await fetch(API_BASE + "/api/call/upload", { method: "POST", body: fd });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || "Upload failed with HTTP " + res.status);
        }
        const data = await res.json();
        $("uploadStatus").textContent = "Analysis complete!";
        $("uploadStatus").style.color = "var(--green)";
        
        let exps = [];
        if (data.risk && data.risk.feature_breakdown) {
          exps = data.risk.feature_breakdown.map(f => f.reason);
        } else if (data.risk && data.risk.explanation) {
          exps = data.risk.explanation;
        } else if (data.explanations) {
          exps = data.explanations;
        }
        
        const attackClassification = data.attack_classification || (data.risk && data.risk.attack_classification);
        const attackType = attackClassification ? attackClassification.primary_attack_type : (data.primary_attack_type || "");
        const secondary = attackClassification ? attackClassification.secondary_indicators : [];
        
        renderDashboard(
          data.risk ? data.risk.score : 0,
          data.risk ? data.risk.level : "low",
          attackType,
          data.risk ? data.risk.action : (data.risk && data.risk.level === "critical" ? "block" : "allow"),
          {
            deepfake: data.deepfake,
            speaker: data.speaker,
            prosody: data.prosody,
            spectral: data.spectral,
            secondary_indicators: secondary,
            explanations: exps,
            transcript: data.transcript,
            transcript_status: data.transcript_status,
            detected_language: data.detected_language
          },
          { session_id: data.filename || "UPLOADED_FILE", input_type: `Uploaded File (${data.format || "audio"})` }
        );
        
      } catch (err) {
        $("uploadStatus").textContent = "Error: " + err.message;
        $("uploadStatus").style.color = "var(--red)";
        toast("Upload error: " + err.message, false);
      } finally {
        $("uploadAudioBtn").disabled = false;
      }
    });
  }

  // --- DEMO LIBRARY ---
  async function loadDemoCases() {
    try {
      const res = await fetch("/api/demo/cases");
      const cases = await res.json();
      const container = $("demo-cases-container");
      if (!container) return;
      
      container.innerHTML = "";
      const caseList = Array.isArray(cases) ? cases : (cases && Array.isArray(cases.cases) ? cases.cases : []);
      caseList.forEach(c => {
        const card = document.createElement("div");
        card.className = "demo-card";
        
        const isAvailable = c.asset_status === "available";
        const isInvalid = c.asset_status === "invalid";
        
        let statusBadge = "";
        let actionBtn = "";
        
        if (isAvailable) {
          statusBadge = `<span class="badge green" style="font-size:10px; padding:2px 6px; background:rgba(34,197,94,0.15); color:#22c55e; border-radius:4px; font-weight:700;">● READY</span>`;
          actionBtn = `<button class="btn sm" id="btn-analyze-${c.case_id}" onclick="window.ParakhVoice.analyzeDemo('${c.case_id}')">&#127908; Analyze Voice</button>`;
        } else if (isInvalid) {
          statusBadge = `<span class="badge red" style="font-size:10px; padding:2px 6px; background:rgba(239,68,68,0.15); color:#ef4444; border-radius:4px; font-weight:700;">● INVALID</span>`;
          actionBtn = `<button class="btn ghost sm" disabled style="opacity:0.5; cursor:not-allowed; color:var(--red);">Asset Invalid</button>`;
        } else {
          statusBadge = `<span class="badge muted" style="font-size:10px; padding:2px 6px; background:rgba(255,255,255,0.06); color:var(--text-2); border-radius:4px; font-weight:600;">○ MISSING</span>`;
          actionBtn = `<button class="btn ghost sm" disabled style="opacity:0.5; cursor:not-allowed;">Asset Not Available</button>`;
        }
        
        const tagHTML = (c.tags || []).map(t => `<span class="demo-tag">${t}</span>`).join("");
        
        card.innerHTML = `
          <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:8px;">
            <h3 style="margin:0; font-size:15px;">${c.title}</h3>
            ${statusBadge}
          </div>
          <div style="font-size:11px; font-weight:700; color:var(--accent); text-transform:uppercase; margin-bottom:6px;">
            ${(c.category || "").replace(/_/g, " ")}
          </div>
          <p style="margin:0 0 10px 0; font-size:12.5px; color:var(--text-2); line-height:1.4;">${c.description}</p>
          <div class="demo-tags" style="margin-bottom:12px;">${tagHTML}</div>
          <div style="display:flex; justify-content:space-between; align-items:center; border-top:1px solid var(--border); padding-top:8px;">
            <span style="font-size:11px; color:var(--text-2);">Expected Risk: <b style="color:var(--text);">${(c.expected_risk_band || 'low').toUpperCase()}</b></span>
            ${actionBtn}
          </div>
        `;
        container.appendChild(card);
      });
    } catch (e) {
      console.error("Failed to load demo cases:", e);
      if ($("demo-cases-container")) {
        $("demo-cases-container").innerHTML = `<div style="color:var(--red);">Failed to load demo cases.</div>`;
      }
    }
  }

  async function analyzeDemo(caseId) {
    if ($("uploadStatus")) {
      $("uploadStatus").textContent = `Analyzing demo scenario (${caseId})...`;
      $("uploadStatus").style.color = "var(--accent)";
    }
    toast(`Running voice analysis on ${caseId}...`, true);
    
    try {
      const res = await fetch(`/api/demo/cases/${caseId}/analyze`, { method: "POST" });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Analysis failed with HTTP " + res.status);
      }
      const data = await res.json();
      if ($("uploadStatus")) {
        $("uploadStatus").textContent = "Scenario analysis complete!";
        $("uploadStatus").style.color = "var(--green)";
      }
      
      let exps = [];
      if (data.risk && data.risk.feature_breakdown) {
        exps = data.risk.feature_breakdown.map(f => f.reason);
      } else if (data.risk && data.risk.explanation) {
        exps = data.risk.explanation;
      } else if (data.explanations) {
        exps = data.explanations;
      }
      
      const attackClassification = data.attack_classification || (data.risk && data.risk.attack_classification);
      const attackType = attackClassification ? attackClassification.primary_attack_type : (data.primary_attack_type || "");
      const secondary = attackClassification ? attackClassification.secondary_indicators : [];
      
      renderDashboard(
        data.risk ? data.risk.score : 0,
        data.risk ? data.risk.level : "low",
        attackType,
        data.risk ? data.risk.action : (data.risk && data.risk.level === "critical" ? "block" : "allow"),
        {
          deepfake: data.deepfake,
          speaker: data.speaker,
          prosody: data.prosody,
          spectral: data.spectral,
          secondary_indicators: secondary,
          explanations: exps,
          transcript: data.transcript,
          transcript_status: data.transcript_status,
          detected_language: data.detected_language
        },
        { session_id: caseId, input_type: `Demo Scenario (${caseId})` }
      );
      toast("Scenario evaluated successfully!", true);
    } catch (e) {
      if ($("uploadStatus")) {
        $("uploadStatus").textContent = e.message;
        $("uploadStatus").style.color = "var(--red)";
      }
      toast("Demo Notice: " + e.message, false);
      console.warn("Demo case analysis notice:", e.message);
    }
  }

  // Load demo cases on startup
  loadDemoCases();

  // Export helper for programmatic/QA browser testing
  window.ParakhVoice = {
    renderDashboard,
    resetDashboard,
    startLiveMic,
    stopLiveMic,
    analyzeDemo
  };

})();

