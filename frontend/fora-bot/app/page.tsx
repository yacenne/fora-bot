"use client"

import { useState } from "react"


export default function MyApp() {
   const [input , setInput ] = useState("") ;
   const [ reply , setReply ] = useState("")  ;
   const [loading , setLoading ] = useState(false) ;

   async function sendMesseges () {
    setLoading(true)
    const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/chat`,{

        method : "POST",
        headers : {"Content-Type" :  "application/json"},
        body : JSON.stringify({prompt : input}),
    });
    const data = await res.json();
    setReply(data.response);
    setLoading(false);
   }
   return (
    <main style = {{ padding : "2rem"}} >
        <h1> Fora AI</h1>

        <input
         value = {input} 
         onChange ={(e) => setInput(e.target.value)}
         placeholder="ask anything"
         />
        
        <button onClick={sendMesseges} disabled = {loading}>
            {loading ? "Thinking..." : "Send"}
        </button>
        <p>{reply}</p>

    </main>
   )

}
 