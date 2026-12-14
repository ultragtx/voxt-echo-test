package main

// Qwen3-ASR on longform.py's excerpts, the way Voxt's GPU meetings run it: Qwen3-ASR 1.7B with its
// draft and Silero, through Voxt's omni runtime. Offline: one Transcribe over the recording. Live: the
// meeting track's meeting.Live, sent 100 ms at a time at real time. Not part of Voxt: run.sh copies it
// into Voxt/app for the run and removes it after.
//
//	VOXTNEW_EVAL=1 VOXTNEW_OMNI_RUNTIME=/Applications/Voxt.app/Contents/Resources/omni \
//	LONGFORM_ITEMS=…/out/longform/items.json LONGFORM_OUT=…/out/longform/qwen.json \
//	LONGFORM_MODE=live runs only the live part on the first recording, LONGFORM_SECONDS cuts it
//	(power.py); each part records its wall-clock start and end (unix seconds).
//	LONGFORM_SEGS=…/out/longform/segs.jsonl LONGFORM_SEGS_OUT=…/out/longform/segs-qwen.json \
//	go test -count=1 -timeout 2h -run '^TestLongformQwen(Segments)?$' -v ./app

import (
	"context"
	"encoding/json"
	"os"
	"strconv"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/sgl-project/sglang-omni/Voxt/internal/asr"
	"github.com/sgl-project/sglang-omni/Voxt/internal/meeting"
	"github.com/sgl-project/sglang-omni/Voxt/internal/models"
	"github.com/sgl-project/sglang-omni/Voxt/internal/omni"
	"github.com/sgl-project/sglang-omni/Voxt/internal/session"
	"github.com/sgl-project/sglang-omni/Voxt/internal/settings"
)

type longformItem struct {
	ID, Lang, Wav string
}

type longformLine struct {
	Start float64 `json:"start"`
	End   float64 `json:"end"`
	Text  string  `json:"text"`
	Lag   float64 `json:"lag"`
}

func TestLongformQwen(t *testing.T) {
	e := evalSetup(t)
	b, err := os.ReadFile(os.Getenv("LONGFORM_ITEMS"))
	if err != nil {
		t.Skip("set LONGFORM_ITEMS to longform.py's items.json")
	}
	var items []longformItem
	if err := json.Unmarshal(b, &items); err != nil {
		t.Fatal(err)
	}
	a, v := longformQwen(t, e)
	ctx := context.Background()
	tuning := session.PieceTuning(settings.Defaults().Tuning.ASR)
	mode := os.Getenv("LONGFORM_MODE")
	if mode != "" {
		items = items[:1]
	}
	unix := func(t time.Time) float64 { return float64(t.UnixNano()) / 1e9 }
	var out []map[string]any
	for _, it := range items {
		pcm := zzPCMLongform(t, it.Wav)
		if secs, err := strconv.Atoi(os.Getenv("LONGFORM_SECONDS")); err == nil {
			pcm = pcm[:min(len(pcm), secs*asr.SampleRate*2)]
		}
		row := map[string]any{"id": it.ID}
		if mode != "live" {
			t0 := time.Now()
			res, err := a.Transcribe(ctx, asr.FileRequest{Audio: pcm, Format: "pcm", SampleRate: asr.SampleRate, Lang: it.Lang})
			if err != nil {
				t.Fatalf("%s offline: %v", it.ID, err)
			}
			row["offline"] = map[string]any{"text": res.Text, "sec": time.Since(t0).Seconds(), "start": unix(t0), "end": unix(time.Now())}
			t.Logf("%s offline in %v", it.ID, time.Since(t0).Round(time.Second))
		}

		ms, err := v.Open(ctx)
		if err != nil {
			t.Fatal(err)
		}
		var mu sync.Mutex
		var lines []longformLine
		start := time.Now()
		l := &meeting.Live{Streamer: a, Req: asr.StreamRequest{SampleRate: asr.SampleRate, Lang: it.Lang, PieceTuning: tuning},
			Source: meeting.SourceSystem, Speech: meeting.NewSpeech(asr.SampleRate, ms), OnCommit: func(s meeting.Segment) {
				mu.Lock()
				defer mu.Unlock()
				if txt := strings.TrimSpace(s.Text); txt != "" {
					lines = append(lines, longformLine{s.Start.Seconds(), s.End.Seconds(), txt, (time.Since(start) - s.End).Seconds()})
				}
			}}
		if err := l.Open(ctx); err != nil {
			t.Fatal(err)
		}
		const chunk = 3200 // 100 ms
		for off := 0; off < len(pcm); off += chunk {
			end := min(len(pcm), off+chunk)
			time.Sleep(time.Until(start.Add(asr.Duration(pcm[:end], asr.SampleRate))))
			if err := l.Push(ctx, pcm[off:end]); err != nil {
				t.Fatalf("%s push: %v", it.ID, err)
			}
		}
		finish := time.Now()
		if err := l.Finish(ctx); err != nil {
			t.Logf("%s finish: %v", it.ID, err)
		}
		took := time.Since(finish)
		ms.Close()
		mu.Lock()
		var texts []string
		for _, x := range lines {
			texts = append(texts, x.Text)
		}
		sep := ""
		if it.Lang == "en" {
			sep = " "
		}
		row["live"] = map[string]any{"text": strings.Join(texts, sep), "lines": lines, "finish": took.Seconds(), "start": unix(start), "end": unix(finish)}
		out = append(out, row)
		t.Logf("%s live: %d lines", it.ID, len(lines))
		mu.Unlock()
	}
	b, _ = json.MarshalIndent(map[string]any{"name": "qwen", "items": out}, "", " ")
	if err := os.WriteFile(os.Getenv("LONGFORM_OUT"), b, 0o644); err != nil {
		t.Fatal(err)
	}
}

// longformQwen is Qwen3-ASR 1.7B with its draft and Silero, as Voxt's GPU meetings load it.
func longformQwen(t *testing.T, e *evalRun) (*omni.ASR, *omni.VAD) {
	exe, _ := os.Executable()
	server, err := omni.Locate(exe)
	if err != nil {
		t.Fatal(err)
	}
	rt := omni.NewRuntime(omni.Config{Binary: server, Log: func(level, msg string) {
		if level != "info" && level != "debug" {
			t.Logf("omni %s: %s", level, msg)
		}
	}})
	t.Cleanup(rt.Close)
	v, err := omni.NewVAD(rt, e.dir(t, models.VADSilero))
	if err != nil {
		t.Fatal(err)
	}
	a, err := omni.NewASR(rt, models.ASRAccurate, e.dir(t, models.ASRAccurate))
	if err != nil {
		t.Fatal(err)
	}
	if d := e.draft(models.ASRAccurate); d != "" {
		a = a.WithDraft(d)
	}
	return a.WithVAD(v), v
}

// TestLongformQwenSegments times one Transcribe per sentence (longform.py segments), after one
// warm-up request.
func TestLongformQwenSegments(t *testing.T) {
	e := evalSetup(t)
	f, err := os.ReadFile(os.Getenv("LONGFORM_SEGS"))
	if err != nil {
		t.Skip("set LONGFORM_SEGS to longform.py's segs.jsonl")
	}
	a, _ := longformQwen(t, e)
	ctx := context.Background()
	sec := map[string]float64{}
	for i, line := range strings.Split(strings.TrimSpace(string(f)), "\n") {
		var it longformItem
		if err := json.Unmarshal([]byte(line), &it); err != nil {
			t.Fatal(err)
		}
		pcm := zzPCMLongform(t, it.Wav)
		if i == 0 {
			if _, err := a.Transcribe(ctx, asr.FileRequest{Audio: pcm, Format: "pcm", SampleRate: asr.SampleRate, Lang: it.Lang}); err != nil {
				t.Fatal(err)
			}
		}
		t0 := time.Now()
		if _, err := a.Transcribe(ctx, asr.FileRequest{Audio: pcm, Format: "pcm", SampleRate: asr.SampleRate, Lang: it.Lang}); err != nil {
			t.Fatalf("%s: %v", it.ID, err)
		}
		sec[it.ID] = time.Since(t0).Seconds()
	}
	b, _ := json.MarshalIndent(map[string]any{"name": "qwen", "sec": sec}, "", " ")
	if err := os.WriteFile(os.Getenv("LONGFORM_SEGS_OUT"), b, 0o644); err != nil {
		t.Fatal(err)
	}
}

// zzPCMLongform is a 16 kHz mono PCM16 WAV's samples.
func zzPCMLongform(t *testing.T, path string) []byte {
	b, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	for off := 12; off+8 <= len(b); {
		id, n := string(b[off:off+4]), int(uint32(b[off+4])|uint32(b[off+5])<<8|uint32(b[off+6])<<16|uint32(b[off+7])<<24)
		if id == "data" {
			return b[off+8 : min(len(b), off+8+n)]
		}
		off += 8 + n + n%2
	}
	t.Fatalf("%s: no data chunk", path)
	return nil
}
