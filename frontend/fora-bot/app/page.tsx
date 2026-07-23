"use client"

import { useState } from "react"


export default MyApp() {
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
    setReply(data.response)
    setLoading(false);
   }
   return (

   )



}
 