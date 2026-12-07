AI-Powered Mock Interview Platform
POC Technical Requirements & Development Specification
Version 1.0 · Draft for Development · 04 December 2026
1. Executive Summary
The objective is to develop a small Proof of Concept (POC) for an AI-powered mock interview application using LiveKit.

The application will simulate a technical interview between a candidate and an AI interviewer. The candidate joins a video interview room, listens to technical questions asked by the AI interviewer, and responds using their microphone.

The application must capture the candidate's voice, convert the speech into text, evaluate the response using an LLM, and generate relevant follow-up questions based on the candidate's answers.

The POC will help us validate:
- LiveKit integration and real-time audio communication.
- Voice capture and Speech-to-Text (STT) capabilities.
- LLM-based technical answer evaluation.
- Text-to-Speech (TTS) capabilities for AI interviewer responses.
- End-to-end interview workflow.
- Provider performance, latency and cost per interview.
- Opportunities for AI model and token-cost optimization.
The POC should remain independent of the existing production platform to accelerate development and feasibility validation.
2. Business Problem Statement
Currently, mock interviews require significant manual effort from competency leads and experienced technical team members.

Competency leads are also involved in project delivery, customer discussions, technical reviews and other responsibilities. Consequently, their availability for conducting mock interviews is limited.

This creates several challenges:
1. Candidates may need to wait for an available competency lead.
2. Scheduling and coordinating mock interviews takes additional time.
3. Competency leads spend considerable time conducting repetitive interviews.
4. Preparing questions and documenting candidate feedback requires manual effort.
5. The interview experience and assessment depth may vary between interviewers.
The proposed AI Mock Interview POC aims to validate whether repeatable interview activities can be automated using AI, reducing dependency on competency leads while maintaining human oversight of assessment quality.
3. POC Objectives
The primary objectives are:
1. Develop a simple web-based interview application.
2. Integrate LiveKit for real-time audio communication.
3. Capture candidate microphone audio.
4. Convert candidate speech into text using STT.
5. Display the conversation transcript in the interview interface.
6. Integrate an LLM to evaluate candidate answers against predefined technical expectations.
7. Generate contextual follow-up questions.
8. Convert AI-generated questions into speech using TTS.
9. Store interview conversations and evaluation results.
10. Measure AI provider costs, response latency and transcription accuracy.
4. POC Scope
4.1 Features included
Feature	Description
Interview room	Candidate joins a LiveKit room through a browser
Custom UI	React-based interview interface
Microphone access	Capture candidate voice
AI interviewer	AI agent joins the LiveKit room
Voice questions	AI asks questions through TTS
Speech recognition	Convert candidate audio into text
Live transcript	Display recognized conversation
LLM evaluation	Evaluate answers against technical expectations
Follow-up questions	Generate relevant follow-up questions
Interview history	Store questions and answers
Assessment report	Generate a basic interview summary
Cost tracking	Track STT, LLM and TTS usage and costs

4.2 Features excluded from the POC
- Resume parsing.
- Client-specific expectation management.
- Candidate preparation plans.
- Organization-level user management.
- HRMS and ATS integration.
- Multiple interviewers or candidates.
- Advanced video integrity monitoring.
- Automated hiring or rejection decisions.
- Production-grade analytics and reporting.
- Model fine-tuning.
5. Proposed Technology Stack
Layer	Technology	Purpose
Frontend	React + TypeScript	Interview interface
Video/audio communication	LiveKit	WebRTC communication
Voice agent runtime	LiveKit Agents (Python)	AI interviewer runtime
Backend	Python + FastAPI	Session and application APIs
Speech-to-Text	Provider to be finalized	Voice-to-text conversion
LLM	Provider/model to be finalized	Answer evaluation and question generation
Text-to-Speech	Provider to be finalized	AI interviewer voice
Database	PostgreSQL	Store sessions, transcripts and assessments
Recording storage	S3-compatible storage, optional	Store audio/video recordings

Important architectural distinction:
- LiveKit handles real-time audio/video transport.
- LiveKit Agents manages the AI voice participant.
- STT converts candidate speech into text.
- LLM evaluates candidate answers and proposes the next question.
- TTS converts AI-generated text into speech.
STT, LLM and TTS providers should be configurable so we can compare alternatives without redesigning the application.
6. High-Level Architecture
React + TypeScript

Candidate interview interface


LiveKit Server

WebRTC audio/video communication


Python LiveKit Agent

Voice capture, speech turn handling and AI orchestration

STT

Speech to text


LLM

Answer evaluation


TTS

Text to speech




FastAPI + PostgreSQL

Session management, transcripts, evaluation and usage metrics


7. Detailed Interview Workflow
Step 1 — Create an interview session
The application should support creating a test interview using a predefined technical profile.

Example:
{
  "role": "Senior Java Developer",
  "experience": "8 years",
  "topics": [
    "Core Java",
    "JVM",
    "Multithreading",
    "Spring Boot",
    "Microservices"
  ],
  "duration_minutes": 10,
  "question_count": 5,
  "max_followups_per_question": 1
}


This configuration will be used by the AI interviewer to conduct the session.
Step 2 — Candidate joins the interview
- Candidate opens the interview application.
- Candidate selects Join Interview.
- Browser requests microphone permission.
- Backend validates the interview session.
- Backend generates a short-lived LiveKit participant token.
- Candidate connects to the LiveKit room.
Step 3 — AI interviewer joins
- Python LiveKit Agent joins the same room.
- Agent initializes the configured STT, LLM and TTS providers.
- AI interviewer greets the candidate.
- AI asks the first technical question.
Step 4 — Candidate voice capture
- Candidate responds using the microphone.
- LiveKit streams candidate audio to the Python agent.
- Agent uses voice activity detection (VAD) and turn detection.
- Once the candidate finishes speaking, the agent sends the audio for transcription.
Step 5 — Speech-to-Text
STT converts candidate audio into readable text.

Example:

Candidate says:
Explain the difference between Runnable and Callable in Java.

The transcript should be:
Candidate:
Explain the difference between Runnable and Callable in Java.


Requirements:
- Support streaming or near-real-time transcription.
- Display interim transcription where supported.
- Store the final transcript.
- Capture timestamps.
- Handle empty or incomplete transcripts.
- Support technical terminology.
If the transcript is unclear, the agent should ask the candidate to repeat the answer rather than penalize the candidate.
Step 6 — LLM answer evaluation
The application sends the candidate's answer and expected concepts to the LLM.

Example input:
{
  "role": "Senior Java Developer",
  "question": "Explain Runnable and Callable.",
  "expected_concepts": [
    "Runnable does not return a result",
    "Callable returns a result",
    "Callable supports checked exceptions",
    "Future can retrieve asynchronous results"
  ],
  "candidate_answer": "Runnable is used for tasks without a return value. Callable can return a value and throw checked exceptions."
}


Expected evaluation structure:
{
  "assessment": "PARTIALLY_CORRECT",
  "demonstrated_concepts": [
    "Runnable does not return a result",
    "Callable returns a result",
    "Callable supports checked exceptions"
  ],
  "missing_concepts": [
    "Future can retrieve asynchronous results"
  ],
  "rationale": "The candidate explained the primary differences but did not discuss retrieving the result through Future.",
  "confidence": 0.91,
  "proposed_action": "FOLLOW_UP",
  "follow_up_question": "How can we retrieve the result returned by a Callable task?"
}


The evaluation must be based on technical meaning, not exact keyword matching.
Step 7 — Adaptive follow-up questions
The application should support a basic adaptive interview flow.
Candidate response	AI behavior
Strong answer	Ask a deeper follow-up or move to the next question
Partially correct	Ask a clarification or practical follow-up
Incorrect	Ask at most one foundational follow-up if useful
No answer	Record as not demonstrated and move forward
Unclear transcript	Ask candidate to repeat

For the POC, limit follow-ups to one per question to control both interview duration and LLM costs.
Step 8 — Text-to-Speech
The AI-generated question must be converted into voice.

Example:

LLM generates:
How can we retrieve the result returned by a Callable task?


TTS converts this into audio, and the Python LiveKit Agent publishes the audio to the interview room.

The UI should also display the same question as text.
Step 9 — Complete the interview
The interview should end when:
- All configured questions are completed.
- Candidate manually ends the session.
- Configured interview duration is reached.
- An unrecoverable technical failure occurs.
Step 10 — Generate interview report
The application should generate a basic report containing:
- Interview session ID.
- Candidate/test identifier.
- Role and experience level.
- Questions asked.
- Candidate responses.
- Complete conversation transcript.
- AI evaluation results.
- Demonstrated and missing concepts.
- Follow-up questions.
- Session duration.
- Provider usage and estimated cost.
8. Interview State Management
The application must control the interview lifecycle deterministically.
State	Description
CREATED	Session created
JOINED	Candidate joined the room
IN_PROGRESS	Interview is running
COMPLETED	All questions completed
ENDED_BY_CANDIDATE	Candidate ended the interview
FAILED	Technical failure

The LLM should never directly control the session lifecycle. It can propose the next action, but application logic must validate that action against configured rules.
9. API Requirements
The initial FastAPI backend can expose the following endpoints.
Method	Endpoint	Purpose
POST	/api/v1/sessions	Create interview session
POST	/api/v1/sessions/{id}/join	Generate LiveKit connection token
POST	/api/v1/sessions/{id}/start	Start interview
GET	/api/v1/sessions/{id}	Get session status
POST	/api/v1/sessions/{id}/turns	Save conversation turn
POST	/api/v1/sessions/{id}/evaluations	Evaluate candidate answer
POST	/api/v1/sessions/{id}/end	End interview
GET	/api/v1/sessions/{id}/report	Get interview report

For the initial implementation, some internal agent operations can call Python modules directly instead of exposing every operation through an HTTP endpoint.
10. Database Requirements
The POC should support these basic entities.
Entity	Important fields
InterviewSession	ID, role, status, room name, start time, end time, duration
RoleProfile	Role, experience level, topics, questions, expected concepts
ConversationTurn	Session ID, sequence number, speaker, text, timestamps
AnswerEvaluation	Session ID, question ID, assessment, evidence, missing concepts
ProviderUsage	Provider, model, capability, token count, audio duration, latency, estimated cost
RecordingMetadata	Recording ID, session ID, storage key, status, consent reference (optional)

Store all timestamps in UTC.

Keep transcript content separate from LLM evaluation results.
11. LLM Cost and Optimization
One of the most important goals of this POC is to understand the cost of conducting a complete AI mock interview.

We should capture the following metrics.
Metric	Purpose
STT audio duration	Calculate transcription cost
TTS audio duration or character count	Calculate voice generation cost
LLM input tokens	Calculate prompt cost
LLM output tokens	Calculate response cost
Number of LLM calls	Identify unnecessary calls
Average LLM latency	Understand response speed
STT latency	Understand transcription delay
TTS latency	Understand voice response delay
Total session cost	Estimate cost per interview

11.1 Cost optimization strategies
1. Compare cost-effective and advanced LLM models.
2. Avoid sending the entire conversation history for every evaluation.
3. Send only the current question, expectation rubric and candidate answer.
4. Use structured JSON output.
5. Set reasonable output token limits.
6. Avoid unnecessary LLM calls for deterministic actions.
7. Cache static questions and expectation profiles.
8. Compare streaming STT and post-turn transcription.
9. Compare multiple TTS providers.
10. Measure cost separately for STT, LLM and TTS.
We should compare at least two LLM model tiers using the same sample interview answers.

Expected POC outcome: An estimated cost breakdown for a 10-minute mock interview, with assumptions and provider pricing clearly documented.
12. Non-Functional Requirements
Category	Requirement
Performance	Measure response latency across STT, LLM and TTS
Reliability	Handle network interruption and provider failures
Security	Keep API keys and LiveKit secrets on the backend
Authentication	Use short-lived LiveKit access tokens
Logging	Track session ID, turn ID and provider calls
Privacy	Inform candidates about audio processing
Recording	Disabled by default; explicit consent required
Maintainability	Use separate provider adapters for STT, LLM and TTS
Scalability	Measure resource usage; production scalability is future scope

13. Error Handling
Scenario	Expected behavior
Microphone permission denied	Show error and allow retry
Candidate does not speak	Ask candidate to repeat or move on after configured attempts
STT returns incomplete text	Request clarification
STT provider failure	Retry within a bounded limit
LLM timeout	Retry once and record failure if unsuccessful
LLM invalid JSON	Validate schema and retry once
TTS failure	Display text and allow retry
LiveKit disconnect	Display reconnect status
Candidate ends interview	Persist existing turns and end session
Interview time expires	Finalize available data and generate report

14. Security and Privacy Requirements
- Inform candidates that their voice is processed using AI services.
- Obtain consent before recording audio/video.
- Keep recordings disabled by default in the first POC unless required.
- Use synthetic or approved test candidate data.
- Store provider API keys securely.
- Do not expose LiveKit secrets in frontend code.
- Restrict transcript and report access.
- Do not use POC evaluation results for automated hiring or rejection.
- Do not treat transcription errors or accent variation as technical knowledge gaps.
15. Testing Requirements
The following tests must be performed.
Test area	Scenarios
LiveKit	Candidate joins, agent joins, audio streaming, disconnect/reconnect
STT	Clear speech, pauses, technical terms, background noise
LLM	Correct, partially correct, incorrect and incomplete answers
TTS	Initial question, follow-up question, playback failure
Interview flow	Question progression, follow-up limit, interview completion
Persistence	Transcript order, evaluation linkage, report retrieval
Cost	Token usage, audio duration, provider call count
Failure handling	STT, LLM, TTS and LiveKit failures

16. POC Implementation Milestones
1. M1 — LiveKit connectivity
   - Setup React application.
   - Setup LiveKit room.
   - Generate backend participant token.
   - Connect candidate microphone.
   - Connect Python LiveKit Agent.
   Deliverable: Candidate and agent can join the same room and exchange audio.
2. M2 — Speech-to-Text
   - Integrate STT provider.
   - Capture candidate voice.
   - Convert speech into text.
   - Display transcript.
   - Store conversation history.
   Deliverable: Candidate speech is reliably transcribed and persisted.
3. M3 — AI interviewer
   - Integrate LLM.
   - Create answer evaluation prompt.
   - Integrate TTS.
   - Generate follow-up questions.
   - Implement deterministic interview state management.
   Deliverable: AI interviewer conducts a short voice-based technical interview.
4. M4 — Interview report and cost tracking
   - Store complete conversation.
   - Generate assessment report.
   - Capture provider usage.
   - Calculate estimated session cost.
   Deliverable: Interview report and usage breakdown.
5. M5 — Feasibility validation
   - Test transcription accuracy.
   - Compare LLM models.
   - Measure latency.
   - Compare provider costs.
   - Document technical limitations.
   Deliverable: POC feasibility and cost analysis.
17. Sample POC Configuration
Use one repeatable test scenario for initial development and comparison.
Parameter	Value
Role	Senior Java Developer
Experience	8 years
Topics	Core Java, JVM, Multithreading, Spring Boot, Microservices
Number of questions	5
Interview duration	10 minutes
Maximum follow-ups	1 per question
Interview language	English
Candidate count	1
AI interviewer count	1

18. Acceptance Criteria
The POC can be considered successful when:
- [ ] Candidate can join a LiveKit room through the browser.
- [ ] Candidate microphone audio reaches the Python agent.
- [ ] AI interviewer can ask questions using voice.
- [ ] Candidate speech is converted into text.
- [ ] Transcript is displayed in the UI.
- [ ] Candidate and AI conversations are stored in order.
- [ ] LLM evaluates candidate answers against configured expectations.
- [ ] AI generates relevant follow-up questions.
- [ ] The application enforces the follow-up limit.
- [ ] Interview completes successfully.
- [ ] Interview report can be retrieved.
- [ ] STT, LLM and TTS usage is captured.
- [ ] Approximate cost per interview can be calculated.
- [ ] Major provider and network failure scenarios are handled.
19. Suggested Project Structure
ai-mock-interview-poc/
│
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── InterviewRoom/
│       │   ├── TranscriptPanel/
│       │   └── InterviewControls/
│       ├── pages/
│       ├── services/
│       └── types/
│
├── backend/
│   └── app/
│       ├── api/
│       ├── sessions/
│       ├── agents/
│       ├── ai/
│       │   ├── stt/
│       │   ├── llm/
│       │   └── tts/
│       ├── evaluation/
│       ├── persistence/
│       ├── telemetry/
│       └── config/
│
├── tests/
├── docs/
├── .env.example
└── README.md


20. Example Environment Configuration
# LiveKit
LIVEKIT_URL=
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=

# Speech-to-Text
STT_PROVIDER=
STT_API_KEY=
STT_MODEL=

# LLM
LLM_PROVIDER=
LLM_API_KEY=
LLM_MODEL=

# Text-to-Speech
TTS_PROVIDER=
TTS_API_KEY=
TTS_MODEL=
TTS_VOICE=

# Application
DATABASE_URL=
APP_BASE_URL=

# Interview configuration
MAX_INTERVIEW_MINUTES=10
MAX_FOLLOWUPS_PER_QUESTION=1
ENABLE_RECORDING=false


21. Final Expected POC Outcome
At the end of the POC, we should have a working application demonstrating the complete voice-based mock interview flow:

Candidate joins → AI asks question → Candidate speaks → STT converts speech to text → LLM evaluates answer → AI generates follow-up → TTS speaks the next question → Transcript and evaluation are saved → Interview report is generated.

In addition, the POC should provide a technical feasibility report covering:
1. LiveKit integration feasibility.
2. STT accuracy for technical interviews.
3. LLM evaluation quality and consistency.
4. TTS quality and response latency.
5. End-to-end interview response time.
6. Cost per interview.
7. Model and prompt optimization opportunities.
8. Technical limitations and recommendations for production development.
The key objective is to prove the end-to-end voice interview experience and understand its cost before expanding into the complete AI Mock Interview Platform.

Recommended development order
My recommendation is to avoid integrating all three AI providers at once. Build and validate each layer independently:
1. LiveKit room + React UI + Python agent.
2. Candidate microphone + STT + transcript persistence.
3. LLM answer evaluation using saved text initially.
4. TTS + AI voice response.
5. Full conversational loop and cost instrumentation.
This makes debugging much easier because we can isolate whether a problem comes from media transport, transcription, LLM evaluation or voice generation.