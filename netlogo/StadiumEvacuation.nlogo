NetLogo 6.3.0
model-info {
  name: "Stadium Evacuation Simulation"
  description: "NetLogo parity model for Mesa-based stadium evacuation simulation"
  version: "1.0"
  author: "Stadium Evacuation Project"
  comment: "This model provides parity testing with the Mesa Python implementation"
}

globals [
  ; Simulation state
  step-count
  evacuation-started?
  evacuation-complete?
  alarm-triggered?
  
  ; Statistics
  total-agents
  evacuated-agents
  panicked-agents
  mean-exit-time
  
  ; Configuration
  num-agents
  grid-width
  grid-height
  num-exits
  obstacle-density
  panic-factor
  tick-limit
  reaction-time-min
  reaction-time-max
  base-speed-mean
  base-speed-sd
  panic-prob
  panic-boost
  exit-capacity
  alarm-delay-ticks
]

patches-own [
  cell-type      ; "wall", "seat", "aisle", "exit", "hazard"
  speed-penalty  ; Movement penalty for this cell
  exit-id        ; Exit identifier
  hazard?        ; Whether this patch is affected by hazard
  queue-len      ; Current queue length at exit
]

turtles-own [
  ; Agent state
  status           ; "seated", "reacting", "evacuating", "panicked", "exited"
  reaction-delay   ; Ticks to wait after alarm
  base-speed       ; Base walking speed
  current-speed    ; Current speed (affected by panic)
  target-exit      ; Target exit position
  path             ; List of patch coordinates for path
  path-index       ; Current position in path
  
  ; Group behavior
  group-id         ; Group identifier for family/friends
  group-leader     ; Reference to group leader
  
  ; Statistics
  start-tick       ; Tick when evacuation started
  exit-tick        ; Tick when agent exited
  total-distance   ; Total distance traveled
  is-panicked?     ; Whether agent is currently panicked
]

to setup
  clear-all
  setup-map
  setup-agents
  setup-exits
  setup-hazards
  reset-ticks
  
  ; Initialize simulation state
  set step-count 0
  set evacuation-started? false
  set evacuation-complete? false
  set alarm-triggered? false
  
  ; Initialize statistics
  set total-agents count turtles
  set evacuated-agents 0
  set panicked-agents 0
  set mean-exit-time 0
  
  ; Load configuration (default values)
  set num-agents 100
  set grid-width 50
  set grid-height 50
  set num-exits 4
  set obstacle-density 0.1
  set panic-factor 0.5
  set tick-limit 2000
  set reaction-time-min 5
  set reaction-time-max 60
  set base-speed-mean 1.0
  set base-speed-sd 0.2
  set panic-prob 0.15
  set panic-boost 0.5
  set exit-capacity 12
  set alarm-delay-ticks 0
  
  print "Stadium Evacuation Simulation initialized"
  print (word "Total agents: " total-agents)
  print (word "Grid size: " grid-width "x" grid-height)
  print (word "Exits: " num-exits)
end

to setup-map
  ; Create basic stadium layout
  ask patches [
              set cell-type "seat"
    set speed-penalty 1.0
    set exit-id -1
    set hazard? false
    set queue-len 0
  ]
  
  ; Create walls around perimeter
  ask patches with [pxcor = 0 or pxcor = grid-width - 1 or pycor = 0 or pycor = grid-height - 1] [
      set cell-type "wall"
      set speed-penalty 0
    ]
    
  ; Create aisles (every 5th row/column)
  ask patches with [(pxcor mod 5 = 0) or (pycor mod 5 = 0)] [
    if cell-type != "wall" [
      set cell-type "aisle"
      set speed-penalty 0.8
    ]
  ]
  
  ; Create obstacles based on density
  let obstacle-count floor (count patches * obstacle-density)
  ask n-of obstacle-count patches with [cell-type != "wall" and cell-type != "aisle"] [
    set cell-type "wall"
    set speed-penalty 0
  ]
end

to setup-agents
  ; Create person agents
  create-turtles num-agents [
    ; Find random seat position
    let pos one-of patches with [cell-type = "seat"]
    if pos != nobody [
      setxy [pxcor] of pos [pycor] of pos
      
      ; Initialize agent properties
        set status "seated"
      set reaction-delay random reaction-time-min + random (reaction-time-max - reaction-time-min)
      set base-speed random-normal base-speed-mean base-speed-sd
        set current-speed base-speed
      set target-exit nobody
      set path []
      set path-index 0
      set group-id random 10  ; Random group assignment
      set group-leader nobody
      set start-tick -1
      set exit-tick -1
      set total-distance 0
        set is-panicked? false
      
      ; Set appearance
        set color blue
      set size 1.5
    ]
  ]
end

to setup-exits
  ; Create exits on edges
  let exit-positions (list
    (list 0 (grid-height / 2))           ; Left edge
    (list (grid-width - 1) (grid-height / 2))  ; Right edge
    (list (grid-width / 2) 0)           ; Top edge
    (list (grid-width / 2) (grid-height - 1))  ; Bottom edge
  )
  
  ; Set up to num-exits exits
  let exit-count min list num-exits length exit-positions
  repeat exit-count [
    let exit-pos item (exit-count - 1) exit-positions
    ask patch (item 0 exit-pos) (item 1 exit-pos) [
      set cell-type "exit"
      set speed-penalty 1.0
      set exit-id exit-count - 1
      set pcolor green
    ]
  ]
end

to setup-hazards
  ; Create hazard zones
  let hazard-count 3
  repeat hazard-count [
    let hazard-pos one-of patches with [cell-type = "seat" and not hazard?]
    if hazard-pos != nobody [
      ask patches in-radius 3 of hazard-pos [
        set hazard? true
        set pcolor red
      ]
    ]
  ]
end

to go
  if ticks > tick-limit or evacuation-complete? [ stop ]
  
  ; Trigger alarm if not already triggered
  if not alarm-triggered? and ticks >= alarm-delay-ticks [
    trigger-alarm
  ]
  
  ; Update agents
  ask turtles with [status != "exited"] [
    evacuate-step
  ]
  
  ; Process exit queues
  process-exit-queues
  
  ; Update statistics
  update-statistics
  
  ; Check termination
  check-termination
  
  tick
  set step-count ticks
end

to trigger-alarm
  set alarm-triggered? true
  set evacuation-started? true
  print (word "EVACUATION ALARM TRIGGERED at tick " ticks)
  
  ; Notify all agents
  ask turtles [
    if status = "seated" [
      set status "reacting"
    ]
  ]
end

to evacuate-step
  ; Handle different agent states
  if status = "seated" [
    ; Wait for alarm
    if evacuation-started? [
      if reaction-delay <= 0 [
        start-evacuation
      ]
    ]
  ]
  
  if status = "reacting" [
    if reaction-delay <= 0 [
      start-evacuation
    ] else [
      set reaction-delay reaction-delay - 1
    ]
  ]
  
  if status = "evacuating" [
    ; Check for panic
    if random-float 1.0 < panic-prob and not is-panicked? [
      trigger-panic
    ]
    
    ; Move toward exit
    move-toward-exit
  ]
  
  if status = "panicked" [
    ; Panic movement
    panic-move
  ]
end

to start-evacuation
  set status "evacuating"
  set start-tick ticks
  
  ; Choose target exit
  choose-target-exit
  
  ; Calculate path
  calculate-path
  
  ; Set appearance
  set color blue
end

to choose-target-exit
  ; Find available exits
  let available-exits patches with [cell-type = "exit"]
  
  if any? available-exits [
    ; Choose nearest exit
    set target-exit min-one-of available-exits [distance myself]
  ]
end

to calculate-path
  ; Simple direct path to exit
  if target-exit != nobody [
    set path [target-exit]
    set path-index 0
  ]
end

to move-toward-exit
  if target-exit = nobody [ return ]
  
  ; Move toward target exit
  let dx [pxcor] of target-exit - pxcor
  let dy [pycor] of target-exit - pycor
  
  ; Normalize movement
  let new-x pxcor + (ifelse-value (dx > 0) [1] [ifelse-value (dx < 0) [-1] [0]])
  let new-y pycor + (ifelse-value (dy > 0) [1] [ifelse-value (dy < 0) [-1] [0]])
  
  ; Check if new position is accessible
  let target-patch patch new-x new-y
  if [cell-type] of target-patch != "wall" [
    ; Apply speed penalty
    let speed-factor [speed-penalty] of target-patch
    if random-float 1.0 < (current-speed * speed-factor) [
      move-to target-patch
      set total-distance total-distance + 1
    ]
  ]
    
    ; Check if reached exit
  if distance target-exit <= 1 [
      join-exit-queue
  ]
end

to trigger-panic
  set is-panicked? true
  set status "panicked"
  set current-speed base-speed * (1 + panic-boost)
  set color orange
end

to panic-move
  ; Random movement when panicked
  let neighbors patches in-radius 1 with [cell-type != "wall"]
  if any? neighbors [
    let target one-of neighbors
    move-to target
    set total-distance total-distance + 1
  ]
  
  ; Check if should return to normal
  if random-float 1.0 < 0.1 [
  set is-panicked? false
  set status "evacuating"
    set current-speed base-speed
  set color blue
  ]
end

to join-exit-queue
  if target-exit != nobody [
    let exit-patch patch [pxcor] of target-exit [pycor] of target-exit
    set [queue-len] of exit-patch [queue-len] of exit-patch + 1
    
    ; Check if can exit immediately
    if [queue-len] of exit-patch <= exit-capacity [
      exit-stadium
    ]
  ]
end

to exit-stadium
          set status "exited"
  set exit-tick ticks
          set color green
  
  ; Update statistics
          set evacuated-agents evacuated-agents + 1
  
  ; Remove from exit queue
  if target-exit != nobody [
    let exit-patch patch [pxcor] of target-exit [pycor] of target-exit
    set [queue-len] of exit-patch [queue-len] of exit-patch - 1
  ]
  
  ; Hide agent
  set hidden? true
end

to process-exit-queues
  ; Process all exit queues
  ask patches with [cell-type = "exit"] [
    if queue-len > 0 [
      ; Allow agents to exit based on capacity
      let agents-here turtles-here with [status != "exited"]
      let can-exit min list exit-capacity count agents-here
      
      ask n-of can-exit agents-here [
        exit-stadium
      ]
    ]
  ]
end

to update-statistics
  set total-agents count turtles with [status != "exited"]
  set panicked-agents count turtles with [is-panicked?]
  
  ; Calculate mean exit time
  let exit-times []
  ask turtles with [status = "exited" and start-tick >= 0 and exit-tick >= 0] [
    set exit-times lput (exit-tick - start-tick) exit-times
  ]
  
  if length exit-times > 0 [
    set mean-exit-time mean exit-times
  ]
end

to check-termination
  ; Check if all agents have evacuated
  if evacuated-agents >= num-agents [
    set evacuation-complete? true
    print (word "All agents evacuated in " ticks " ticks!")
    print (word "Mean exit time: " mean-exit-time " ticks")
    stop
  ]
  
  ; Check step limit
  if ticks >= tick-limit [
    print (word "Simulation reached tick limit: " ticks)
    stop
  ]
end

to export-csv
  ; Export simulation results to CSV
  let filename (word "stadium_evacuation_" ticks ".csv")
  
  ; Create CSV content
  let csv-content (word "Tick,Total_Agents,Evacuated_Agents,Panicked_Agents,Mean_Exit_Time\n")
  set csv-content (word csv-content ticks "," total-agents "," evacuated-agents "," panicked-agents "," mean-exit-time)
  
  ; Write to file
  file-open filename
  file-print csv-content
  file-close
  
  print (word "Results exported to " filename)
end

to-report get-statistics
  report (list
    ticks
    total-agents
    evacuated-agents
    panicked-agents
    mean-exit-time
    evacuation-started?
    evacuation-complete?
  )
end
